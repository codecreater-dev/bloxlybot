import io
import os
import discord
from discord.ext import commands
import random
import asyncio
import time

TOKEN = os.getenv("TOKEN")

if not TOKEN:
    print("❌ ERROR: Bot token not found in environment variables.")
    exit(1)

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents)

# Configuration - Replace these with your actual IDs
TOKEN = os.getenv("DISCORD_TOKEN")
TICKET_CATEGORY_ID = 1378126989856346413  # Replace with your ticket category ID
ARCHIVE_CHANNEL_ID = 1386706251030855740  # Replace with your archive channel ID
SETUP_CHANNEL_ID = 1378128360278065358    # Replace with channel where dropdown will be sent
# Bot setup
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents)
# Ticket Modal Form
class TicketModal(discord.ui.Modal, title="Create Ticket"):
    def __init__(self, ticket_type):
        super().__init__()
        self.ticket_type = ticket_type
        
    product_service = discord.ui.TextInput(
        label="Product/Service Request",
        placeholder="Describe what you need (e.g., logo design, website, etc.)",
        required=True,
        max_length=100
    )
    
    payment_option = discord.ui.TextInput(
        label="Payment Option",
        placeholder="PayPal or CashApp only",
        required=True,
        max_length=50
    )
    
    verification_info = discord.ui.TextInput(
        label="Verification Info (Optional)",
        placeholder="Any verification details if needed",
        required=False,
        max_length=200
    )
    async def on_submit(self, interaction: discord.Interaction):
        # Validate payment option
        payment_lower = self.payment_option.value.lower()
        if "paypal" not in payment_lower and "cashapp" not in payment_lower and "cash app" not in payment_lower:
            await interaction.response.send_message(
                "❌ Payment option must be PayPal or CashApp only.", 
                ephemeral=True
            )
            return
        # Create channel name from product/service request
        channel_name = re.sub(r'[^a-zA-Z0-9\s]', '', self.product_service.value)
        channel_name = re.sub(r'\s+', '-', channel_name.strip().lower())
        channel_name = f"ticket-{channel_name[:20]}"  # Limit length
        
        # Get guild and category
        guild = interaction.guild
        category = discord.utils.get(guild.categories, id=TICKET_CATEGORY_ID)
        
        if not category:
            await interaction.response.send_message(
                "❌ Ticket category not found. Please contact an admin.", 
                ephemeral=True
            )
            return
        try:
            # Create ticket channel
            ticket_channel = await guild.create_text_channel(
                name=channel_name,
                category=category,
                topic=f"Ticket opened by {interaction.user.display_name}"
            )
            
            # Set permissions
            await ticket_channel.set_permissions(guild.default_role, view_channel=False)
            await ticket_channel.set_permissions(
                interaction.user, 
                view_channel=True, 
                send_messages=True, 
                attach_files=True,
                embed_links=True
            )
            
            # Give admins access
            for member in guild.members:
                if member.guild_permissions.administrator:
                    await ticket_channel.set_permissions(
                        member, 
                        view_channel=True, 
                        send_messages=True,
                        manage_messages=True
                    )
            
            # Create ticket embed
            embed = discord.Embed(
                title=f"🎫 {self.ticket_type} Ticket",
                description=f"**Opened by:** {interaction.user.mention}\n**Created:** {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                color=0x00ff90
            )
            embed.add_field(
                name="📋 Product/Service Request", 
                value=self.product_service.value, 
                inline=False
            )
            embed.add_field(
                name="💳 Payment Option", 
                value=self.payment_option.value, 
                inline=True
            )
            embed.add_field(
                name="🔐 Verification Info", 
                value=self.verification_info.value or "None provided", 
                inline=True
            )
            
            # Send initial message
            await ticket_channel.send(embed=embed)
            
            # Send instructions
            instructions = (
                "**# Use !prices to check prices.**\n"
                "**# Use !payment for payment info.**"
            )
            await ticket_channel.send(instructions)
            
            # Ping user with instructions
            await ticket_channel.send(
                f"{interaction.user.mention} — please follow the instructions above or ping a seller.",
                view=TicketControls()
            )
            
            await interaction.response.send_message(
                f"✅ Ticket created successfully! {ticket_channel.mention}",
                ephemeral=True
            )
            
        except Exception as e:
            await interaction.response.send_message(
                f"❌ Error creating ticket: {str(e)}",
                ephemeral=True
            )
# Ticket Creation Dropdown
class TicketDropdown(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(
                label="🛒 Shop",
                description="Purchase products or services",
                value="shop"
            ),
            discord.SelectOption(
                label="🛠️ Support",
                description="Get help or technical support",
                value="support"
            )
        ]
        super().__init__(
            placeholder="Select a ticket type...",
            options=options,
            min_values=1,
            max_values=1
        )
    async def callback(self, interaction: discord.Interaction):
        ticket_type = "Shop" if self.values[0] == "shop" else "Support"
        await interaction.response.send_modal(TicketModal(ticket_type))
class TicketDropdownView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketDropdown())
# Ticket Control Buttons
class TicketControls(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    @discord.ui.button(label="🔒 Close Ticket", style=discord.ButtonStyle.red)
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel = interaction.channel
        
        # Rename channel to closed-
        new_name = f"closed-{channel.name.replace('ticket-', '')}"
        await channel.edit(name=new_name)
        
        # Remove non-admin users
        for member in channel.members:
            if not member.guild_permissions.administrator and member != interaction.guild.me:
                await channel.set_permissions(member, view_channel=False)
        
        embed = discord.Embed(
            title="🔒 Ticket Closed",
            description=f"Ticket closed by {interaction.user.mention}",
            color=0xff0000,
            timestamp=datetime.datetime.now()
        )
        
        await interaction.response.send_message(embed=embed, view=DeleteTicketView())
class DeleteTicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    @discord.ui.button(label="📄 Transcript + Delete", style=discord.ButtonStyle.danger)
    async def delete_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message(
                "❌ Only administrators can delete tickets.",
                ephemeral=True
            )
            return
        
        await interaction.response.defer()
        
        # Generate transcript
        transcript = await generate_transcript(interaction.channel)
        
        # Send to archive channel
        archive_channel = interaction.guild.get_channel(ARCHIVE_CHANNEL_ID)
        if archive_channel:
            file = discord.File(
                fp=transcript,
                filename=f"{interaction.channel.name}-transcript.txt"
            )
            
            embed = discord.Embed(
                title="🗂️ Ticket Transcript",
                description=f"**Channel:** {interaction.channel.name}\n**Deleted by:** {interaction.user.mention}\n**Date:** {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                color=0x9932cc
            )
            
            await archive_channel.send(embed=embed, file=file)
        
        # Delete the channel
        await interaction.channel.delete()
# Transcript Generation
async def generate_transcript(channel):
    transcript = io.StringIO()
    transcript.write(f"Transcript for {channel.name}\n")
    transcript.write(f"Generated on: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    transcript.write("=" * 50 + "\n\n")
    
    messages = []
    async for message in channel.history(limit=1000, oldest_first=True):
        messages.append(message)
    
    for message in messages:
        timestamp = message.created_at.strftime('%Y-%m-%d %H:%M:%S')
        author = f"{message.author.display_name}#{message.author.discriminator}"
        
        content = message.content
        if message.attachments:
            content += f" [Attachments: {', '.join([att.filename for att in message.attachments])}]"
        
        transcript.write(f"[{timestamp}] {author}: {content}\n")
    
    transcript.seek(0)
    return transcript
# Commands
@bot.command(name='add')
async def add_user(ctx, user: discord.Member):
    """Add a user to the current ticket"""
    if not ctx.channel.name.startswith(('ticket-', 'closed-')):
        await ctx.send("❌ This command can only be used in ticket channels.")
        return
    
    await ctx.channel.set_permissions(
        user,
        view_channel=True,
        send_messages=True,
        attach_files=True,
        embed_links=True
    )
    
    embed = discord.Embed(
        title="👥 User Added",
        description=f"{user.mention} has been added to this ticket by {ctx.author.mention}",
        color=0x00ff90
    )
    await ctx.send(embed=embed)
@bot.command(name='close')
async def close_ticket_command(ctx):
    """Close the current ticket"""
    if not ctx.channel.name.startswith('ticket-'):
        await ctx.send("❌ This command can only be used in open ticket channels.")
        return
    
    # Rename channel
    new_name = f"closed-{ctx.channel.name.replace('ticket-', '')}"
    await ctx.channel.edit(name=new_name)
    
    # Remove non-admin users
    for member in ctx.channel.members:
        if not member.guild_permissions.administrator and member != ctx.guild.me:
            await ctx.channel.set_permissions(member, view_channel=False)
    
    embed = discord.Embed(
        title="🔒 Ticket Closed",
        description=f"Ticket closed by {ctx.author.mention}",
        color=0xff0000,
        timestamp=datetime.datetime.now()
    )
    
    await ctx.send(embed=embed, view=DeleteTicketView())
@bot.command(name='delete')
async def delete_ticket_command(ctx):
    """Delete the current ticket (Admin only)"""
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Only administrators can delete tickets.")
        return
    
    if not ctx.channel.name.startswith(('ticket-', 'closed-')):
        await ctx.send("❌ This command can only be used in ticket channels.")
        return
    
    # Generate transcript
    transcript = await generate_transcript(ctx.channel)
    
    # Send to archive channel
    archive_channel = ctx.guild.get_channel(ARCHIVE_CHANNEL_ID)
    if archive_channel:
        file = discord.File(
            fp=transcript,
            filename=f"{ctx.channel.name}-transcript.txt"
        )
        
        embed = discord.Embed(
            title="🗂️ Ticket Transcript",
            description=f"**Channel:** {ctx.channel.name}\n**Deleted by:** {ctx.author.mention}\n**Date:** {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            color=0x9932cc
        )
        
        await archive_channel.send(embed=embed, file=file)
    
    await ctx.send("🗑️ Deleting ticket in 3 seconds...")
    await asyncio.sleep(3)
    await ctx.channel.delete()
@bot.command(name='setup')
async def setup_tickets(ctx):
    """Setup the ticket system (Admin only)"""
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Only administrators can setup the ticket system.")
        return
    
    embed = discord.Embed(
        title="🎫 Create a Ticket",
        description="Select a ticket type below to get started. Our team will assist you as soon as possible!",
        color=0x3498db
    )
    embed.add_field(
        name="🛒 Shop",
        value="Purchase products or services",
        inline=True
    )
    embed.add_field(
        name="🛠️ Support",
        value="Get help or technical support",
        inline=True
    )
    embed.set_footer(text="Click the dropdown below to create your ticket")
    
    await ctx.send(embed=embed, view=TicketDropdownView())
@bot.command(name='prices')
async def prices(ctx):
    """Show pricing information"""
    embed = discord.Embed(
        title="💰 Pricing Information",
        description="Here are our current prices:",
        color=0xffd700
    )
    embed.add_field(
        name="📝 Basic Services",
        value="• Logo Design: $25\n• Website: $100\n• Social Media Kit: $50",
        inline=False
    )
    embed.add_field(
        name="💼 Premium Services",
        value="• Custom Application: $200+\n• Branding Package: $150\n• Consultation: $75/hour",
        inline=False
    )
    embed.set_footer(text="Prices may vary based on complexity. Contact us for custom quotes!")
    
    await ctx.send(embed=embed)
@bot.command(name='payment')
async def payment_info(ctx):
    """Show payment information"""
    embed = discord.Embed(
        title="💳 Payment Information",
        description="We accept the following payment methods:",
        color=0x28a745
    )
    embed.add_field(
        name="💳 PayPal",
        value="Send payments to: your-paypal@email.com\n**Important:** Use Friends & Family",
        inline=False
    )
    embed.add_field(
        name="💵 CashApp",
        value="Send payments to: $YourCashApp\n**Important:** Include your Discord username",
        inline=False
    )
    embed.add_field(
        name="⚠️ Important Notes",
        value="• Payment must be sent before work begins\n• Refunds available within 24 hours\n• Include your Discord username in payment notes",
        inline=False
    )
    
    await ctx.send(embed=embed)
# Bot Events
@bot.event
async def on_ready():
    print(f'✅ {bot.user} is online!')
    print(f'Bot ID: {bot.user.id}')
    print(f'Servers: {len(bot.guilds)}')
    
    # Sync commands (for slash commands if needed later)
    try:
        synced = await bot.tree.sync()
        print(f'Synced {len(synced)} command(s)')
    except Exception as e:
        print(f'Failed to sync commands: {e}')
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ You don't have permission to use this command.")
    elif isinstance(error, commands.MemberNotFound):
        await ctx.send("❌ User not found. Please mention a valid user.")
    else:
        await ctx.send(f"❌ An error occurred: {str(error)}")
        print(f"Error: {error}")
# Error handling for missing token
if not TOKEN:
    print("❌ ERROR: Bot token not found!")
    print("Please set your DISCORD_TOKEN environment variable.")
    exit(1)
# Run the bot
if __name__ == "__main__":

PRIVATE_SERVER_LINKS = [
    "https://www.roblox.com/share?code=424aed961ebc7b408314f988ab972c83&type=Server",
    "https://www.roblox.com/share?code=069cfe93de249e43b7418a5f5a2b6e47&type=Server",
    "https://www.roblox.com/share?code=d764f58b7fb07b45a4082f42f91e4cea&type=Server",
    "https://www.roblox.com/share?code=75f1868a53b6494a8c83b13f680da795&type=Server",
    "https://www.roblox.com/share?code=c666e696254f4c46bcdb611068df3a21&type=Server",
    "https://www.roblox.com/share?code=7078cd67eca6cb409d3085592ddc8115&type=Server",
]

used_links = {}
REFRESH_TIME = 300  # 5 minutes

VOUCHES_CHANNEL_ID = 1378129031202865162
ORDER_CHANNEL_ID = 1378128360278065358
PRICES_CHANNEL_ID = 1379768871191318548
PRICES_MESSAGE_ID = 1383300514485108787

@bot.event
async def on_ready():
    print(f'✅ Bot is online as {bot.user} (ID: {bot.user.id})')
    bot.loop.create_task(clean_used_links())

@bot.event
async def on_member_join(member):
    order_channel = bot.get_channel(ORDER_CHANNEL_ID)
    vouch_channel = bot.get_channel(VOUCHES_CHANNEL_ID)

    if order_channel:
        msg = await order_channel.send(f"🛍️ {member.mention} Buy Pets/Request Our Services Here! 🛍️")
        await asyncio.sleep(5)
        await msg.delete()

    if vouch_channel:
        msg = await vouch_channel.send(f"🎉 {member.mention} Check Out Our Reputable Vouches! 🎉")
        await asyncio.sleep(5)
        await msg.delete()

@bot.event
async def on_message(message):
    if message.channel.id == VOUCHES_CHANNEL_ID and not message.author.bot:
        await message.add_reaction("❤️")
    await bot.process_commands(message)

def admin_only():
    async def predicate(ctx):
        if ctx.command.name in ["payment", "prices"]:
            return True
        if ctx.author.guild_permissions.administrator:
            return True
        await ctx.send("❌ You don't have access to this command.")
        return False
    return commands.check(predicate)

@bot.command()
@admin_only()
async def gardenps(ctx):
    now = time.time()
    available_links = [link for link in PRIVATE_SERVER_LINKS if link not in used_links or now - used_links[link] > REFRESH_TIME]

    if not available_links:
        await ctx.send("⏳ All private server links are in use. Please try again shortly.")
        return

    chosen = random.choice(available_links)
    used_links[chosen] = now

    embed = discord.Embed(
        title="✅ Join the Private Server",
        description=(
            "Click the link below or copy it manually:\n"
            f"```{chosen}```\n"
            f"🔗 [Join Server]({chosen})"
        ),
        color=0x2ecc71  # Green color
    )
    await ctx.send(embed=embed)

@bot.command()
@admin_only()
async def pslist(ctx):
    now = time.time()
    lines = []
    for link in PRIVATE_SERVER_LINKS:
        if link in used_links:
            time_left = max(0, REFRESH_TIME - (now - used_links[link]))
            lines.append(f"❌ {link} (Refresh in {int(time_left)}s)")
        else:
            lines.append(f"✅ {link} (Available)")
    await ctx.send("\n".join(lines))

@bot.command()
async def prices(ctx):
    channel = bot.get_channel(PRICES_CHANNEL_ID)
    if not channel:
        await ctx.send("❌ Could not find the prices channel.")
        return
    try:
        message = await channel.fetch_message(1394163381442969630)
        await ctx.send(message.content)
    except:
        await ctx.send("❌ Unable to fetch prices message.")

@bot.command()
async def payment(ctx):
    embed = discord.Embed(
        title="💳 PAYMENT INFORMATION",
        description=(
            "**📢 IMPORTANT NOTICE**\n"
            "All payments **must** be sent as **'Friends & Family'**.\n"
            "❌ If you send it as **'Goods & Services'**, your order **will not** be filled — **no exceptions**.\n\n"
            "➡️ After paying, **ping your seller in this channel**.\n"
            "Please be patient while your order is processed."
        ),
        color=0xff0000
    )

    embed.add_field(
        name="__**━━ <:paypal:1388958258559189137> PAYPAL ━━**__",
        value=(
            "⚠️ **DO NOT PUT ANYTHING IN THE PAYMENT NOTE!**\n\n"
            "**PayPal Link:** **[Click Here](https://www.paypal.me/josephc2421)**\n"
       
        ),
        inline=False
    )

    embed.add_field(
        name="__**━━ <:cashapp:1388957465474764950> CASHAPP ━━**__",
        value=(
            "⚠️ **WHEN PAYING:**\n"
            "➡️ **DO NOT PUT ANYTHING IN THE NOTE**\n"
            "➡️ **ONLY PUT YOUR TOTAL AMOUNT**\n\n"
            "**[CLICK HERE TO PAY VIA CASHAPP](https://cash.app/$bloxlymarket)**\n\u200b"
        ),
        inline=False
    )

    embed.add_field(
        name="__**━━ 🛒 WEBSITE STORE ━━**__",
        value=(
            "⚠️ **ONLY USE THE WEBSITE IF YOU DON'T HAVE OTHER PAYMENT OPTIONS**\n\n"
            "**[BloxlyMart Store](https://payhip.com/BloxlyMarket)**\n\u200b"
        ),
        inline=False
    )

    await ctx.send(embed=embed)

@bot.command()
async def cmds(ctx):
    cmds_list = [
        "!gardenps - Get a private server link (Admin only)",
        "!pslist - View all PS links and cooldowns (Admin only)",
        "!prices - Fetch prices message",
        "!payment - Show payment instructions",
        "!cbverify - Candy Blossom verification steps (Admin only)",
        "!cmds - List all bot commands"
    ]
    await ctx.send("**Available Commands:**\n" + "\n".join(cmds_list))

async def clean_used_links():
    while True:
        now = time.time()
        for link in list(used_links):
            if now - used_links[link] > REFRESH_TIME:
                del used_links[link]
        await asyncio.sleep(60)

bot.run(TOKEN)
