import io
import os
import discord
from discord.ext import commands
import random
import asyncio
import time
import datetime
import re
# Bot token from environment variable
TOKEN = os.getenv("TOKEN")
if not TOKEN:
    print("❌ ERROR: Bot token not found in environment variables.")
    print("Please set the TOKEN environment variable with your Discord bot token.")
    exit(1)
# Bot setup with intents
intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)
# ============================================================================
# CONFIGURATION - Replace these IDs with your actual Discord channel/category IDs
# ============================================================================
# Ticket System Configuration
TICKET_CATEGORY_ID = 1378491378518200394      # Category where tickets will be created
ARCHIVE_CHANNEL_ID = 1386706251030855740      # Channel where ticket transcripts are sent
SETUP_CHANNEL_ID = 1378128360278065358        # Channel where you'll run !setup
# Other Channel IDs
VOUCHES_CHANNEL_ID = 1378129031202865162      # Channel where vouches are posted
ORDER_CHANNEL_ID = 1378128360278065358        # Channel for order notifications
PRICES_CHANNEL_ID = 1379768871191318548      # Channel containing prices message
PRICES_MESSAGE_ID = 1394163381442969630      # Specific message ID for prices
# Private Server Links (Roblox)
PRIVATE_SERVER_LINKS = [
    "https://www.roblox.com/share?code=424aed961ebc7b408314f988ab972c83&type=Server",
    "https://www.roblox.com/share?code=069cfe93de249e43b7418a5f5a2b6e47&type=Server",
    "https://www.roblox.com/share?code=d764f58b7fb07b45a4082f42f91e4cea&type=Server",
    "https://www.roblox.com/share?code=75f1868a53b6494a8c83b13f680da795&type=Server",
    "https://www.roblox.com/share?code=c666e696254f4c46bcdb611068df3a21&type=Server",
    "https://www.roblox.com/share?code=7078cd67eca6cb409d3085592ddc8115&type=Server",
]
# Timing Configuration
REFRESH_TIME = 300  # 5 minutes for private server links
MESSAGE_DELETE_DELAY = 5  # 5 seconds for auto-delete messages
# Global variables
used_links = {}
# ============================================================================
# ADMIN PERMISSION DECORATOR
# ============================================================================
def admin_only():
    """Decorator that allows only admins to use commands, except for 'payment' and 'prices'"""
    async def predicate(ctx):
        # Allow everyone to use payment and prices commands
        if ctx.command.name in ["payment", "prices"]:
            return True
        # Check if user has admin permissions
        if ctx.author.guild_permissions.administrator:
            return True
        await ctx.send("❌ You don't have access to this command.")
        return False
    return commands.check(predicate)
# ============================================================================
# BACKGROUND TASKS
# ============================================================================
async def clean_used_links():
    """Background task that cleans expired private server links every minute"""
    while True:
        try:
            now = time.time()
            # Remove expired links
            for link in list(used_links.keys()):
                if now - used_links[link] > REFRESH_TIME:
                    del used_links[link]
            await asyncio.sleep(60)  # Check every minute
        except Exception as e:
            print(f"❌ Error in clean_used_links: {e}")
            await asyncio.sleep(60)
# ============================================================================
# TICKET SYSTEM CLASSES
# ============================================================================
class TicketModal(discord.ui.Modal, title="Create Ticket"):
    """Modal form that appears when user selects ticket type"""
    
    def __init__(self, ticket_type):
        super().__init__()
        self.ticket_type = ticket_type
        
    # Product/Service input field
    product_service = discord.ui.TextInput(
        label="Product/Service Request",
        placeholder="Describe what you need (e.g., logo design, website, etc.)",
        required=True,
        max_length=100
    )
    
    # Payment option input field
    payment_option = discord.ui.TextInput(
        label="Payment Option",
        placeholder="PayPal, CashApp, Card, etc",
        required=True,
        max_length=50
    )
    
    # Optional verification info
    verification_info = discord.ui.TextInput(
        label="Verification Info (Optional)",
        placeholder="Any verification details if needed",
        required=False,
        max_length=200
    )
    async def on_submit(self, interaction: discord.Interaction):
        """Handles ticket creation when modal is submitted"""
        try:
            # Validate payment option (must be PayPal or CashApp)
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
            channel_name = f"ticket-{channel_name[:20]}"  # Limit to 20 characters
            
            # Get guild and ticket category
            guild = interaction.guild
            category = discord.utils.get(guild.categories, id=TICKET_CATEGORY_ID)
            
            if not category:
                await interaction.response.send_message(
                    "❌ Ticket category not found. Please contact an admin.", 
                    ephemeral=True
                )
                return
            # Create the ticket channel
            ticket_channel = await guild.create_text_channel(
                name=channel_name,
                category=category,
                topic=f"Ticket opened by {interaction.user.display_name}"
            )
            
            # Set channel permissions
            await ticket_channel.set_permissions(guild.default_role, view_channel=False)  # Hide from everyone
            await ticket_channel.set_permissions(
                interaction.user, 
                view_channel=True, 
                send_messages=True, 
                attach_files=True,
                embed_links=True
            )
            
            # Give all administrators access to the ticket
            for member in guild.members:
                if member.guild_permissions.administrator:
                    await ticket_channel.set_permissions(
                        member, 
                        view_channel=True, 
                        send_messages=True,
                        manage_messages=True
                    )
            
            # Create and send ticket information embed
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
            
            await ticket_channel.send(embed=embed)
            
            # Send usage instructions
            instructions = (
                "**# Use !prices to check prices.**\n"
                "**# Use !payment for payment info.**"
            )
            await ticket_channel.send(instructions)
            
            # Ping user with final instructions and add control buttons
            await ticket_channel.send(
                f"{interaction.user.mention} — please follow the instructions above or ping a seller.",
                view=TicketControls()
            )
            
            # Confirm ticket creation to user
            await interaction.response.send_message(
                f"✅ Ticket created successfully! {ticket_channel.mention}",
                ephemeral=True
            )
            
        except Exception as e:
            print(f"❌ Error creating ticket: {e}")
            await interaction.response.send_message(
                f"❌ Error creating ticket: {str(e)}",
                ephemeral=True
            )
class TicketDropdown(discord.ui.Select):
    """Dropdown menu for selecting ticket type"""
    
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
        """Opens the ticket modal when user selects from dropdown"""
        ticket_type = "Shop" if self.values[0] == "shop" else "Support"
        await interaction.response.send_modal(TicketModal(ticket_type))
class TicketDropdownView(discord.ui.View):
    """View containing the ticket dropdown menu"""
    
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketDropdown())
class TicketControls(discord.ui.View):
    """Control buttons for ticket management"""
    
    def __init__(self):
        super().__init__(timeout=None)
    @discord.ui.button(label="🔒 Close Ticket", style=discord.ButtonStyle.red)
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Closes the ticket (anyone can use this)"""
        try:
            channel = interaction.channel
            
            # Rename channel to indicate it's closed
            new_name = f"closed-{channel.name.replace('ticket-', '')}"
            await channel.edit(name=new_name)
            
            # Remove access for non-admin users
            for member in channel.members:
                if not member.guild_permissions.administrator and member != interaction.guild.me:
                    await channel.set_permissions(member, view_channel=False)
            
            # Send closure confirmation
            embed = discord.Embed(
                title="🔒 Ticket Closed",
                description=f"Ticket closed by {interaction.user.mention}",
                color=0xff0000,
                timestamp=datetime.datetime.now()
            )
            
            await interaction.response.send_message(embed=embed, view=DeleteTicketView())
            
        except Exception as e:
            print(f"❌ Error closing ticket: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while closing the ticket.",
                ephemeral=True
            )
class DeleteTicketView(discord.ui.View):
    """Delete button for closed tickets (admin only)"""
    
    def __init__(self):
        super().__init__(timeout=None)
    @discord.ui.button(label="📄 Transcript + Delete", style=discord.ButtonStyle.danger)
    async def delete_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Deletes ticket and saves transcript (admin only)"""
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message(
                "❌ Only administrators can delete tickets.",
                ephemeral=True
            )
            return
        
        try:
            await interaction.response.defer()
            
            # Generate full transcript of the channel
            transcript = await generate_transcript(interaction.channel)
            
            # Send transcript to archive channel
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
            
            # Delete the ticket channel
            await interaction.channel.delete()
            
        except Exception as e:
            print(f"❌ Error deleting ticket: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while deleting the ticket.",
                ephemeral=True
            )
# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================
async def generate_transcript(channel):
    """Generates a text transcript of the entire channel history"""
    try:
        transcript = io.StringIO()
        transcript.write(f"Transcript for {channel.name}\n")
        transcript.write(f"Generated on: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        transcript.write("=" * 50 + "\n\n")
        
        # Collect all messages (up to 1000)
        messages = []
        async for message in channel.history(limit=1000, oldest_first=True):
            messages.append(message)
        
        # Write each message to transcript
        for message in messages:
            timestamp = message.created_at.strftime('%Y-%m-%d %H:%M:%S')
            author = f"{message.author.display_name}#{message.author.discriminator}"
            
            content = message.content
            if message.attachments:
                content += f" [Attachments: {', '.join([att.filename for att in message.attachments])}]"
            
            transcript.write(f"[{timestamp}] {author}: {content}\n")
        
        transcript.seek(0)
        return transcript
        
    except Exception as e:
        print(f"❌ Error generating transcript: {e}")
        # Return error transcript if generation fails
        error_transcript = io.StringIO()
        error_transcript.write(f"Error generating transcript: {str(e)}\n")
        error_transcript.seek(0)
        return error_transcript
# ============================================================================
# BOT EVENTS
# ============================================================================
@bot.event
async def on_ready():
    """Fires when bot successfully connects to Discord"""
    print(f'✅ Bot is online as {bot.user} (ID: {bot.user.id})')
    print(f'Connected to {len(bot.guilds)} server(s)')
    
    # Start background cleanup task
    bot.loop.create_task(clean_used_links())
    
    # Sync slash commands (if any)
    try:
        synced = await bot.tree.sync()
        print(f'Synced {len(synced)} slash command(s)')
    except Exception as e:
        print(f'Failed to sync commands: {e}')
@bot.event
async def on_member_join(member):
    """Welcomes new members with temporary messages"""
    try:
        order_channel = bot.get_channel(ORDER_CHANNEL_ID)
        vouch_channel = bot.get_channel(VOUCHES_CHANNEL_ID)
        # Send welcome message in order channel (auto-deletes after 5 seconds)
        if order_channel:
            msg = await order_channel.send(f"🛍️ {member.mention} Buy Pets/Request Our Services Here! 🛍️")
            await asyncio.sleep(MESSAGE_DELETE_DELAY)
            await msg.delete()
        # Send welcome message in vouches channel (auto-deletes after 5 seconds)
        if vouch_channel:
            msg = await vouch_channel.send(f"🎉 {member.mention} Check Out Our Reputable Vouches! 🎉")
            await asyncio.sleep(MESSAGE_DELETE_DELAY)
            await msg.delete()
            
    except Exception as e:
        print(f"❌ Error handling member join: {e}")
@bot.event
async def on_message(message):
    """Handles message events (auto-reacts to vouches)"""
    try:
        # Auto-react with heart emoji to messages in vouches channel
        if message.channel.id == VOUCHES_CHANNEL_ID and not message.author.bot:
            await message.add_reaction("❤️")
        
        # Process commands
        await bot.process_commands(message)
        
    except Exception as e:
        print(f"❌ Error handling message: {e}")
@bot.event
async def on_command_error(ctx, error):
    """Global error handler for commands"""
    if isinstance(error, commands.CommandNotFound):
        return  # Ignore unknown commands
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ You don't have permission to use this command.")
    elif isinstance(error, commands.MemberNotFound):
        await ctx.send("❌ User not found. Please mention a valid user.")
    else:
        await ctx.send(f"❌ An error occurred: {str(error)}")
        print(f"Command error: {error}")
# ============================================================================
# TICKET SYSTEM COMMANDS
# ============================================================================
@bot.command(name='setup')
async def setup_tickets(ctx):
    """Sets up the ticket system dropdown (Admin only)"""
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Only administrators can setup the ticket system.")
        return
    
    try:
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
        
    except Exception as e:
        print(f"❌ Error setting up tickets: {e}")
        await ctx.send("❌ An error occurred while setting up the ticket system.")
@bot.command(name='add')
async def add_user(ctx, user: discord.Member):
    """Adds a user to the current ticket channel"""
    if not ctx.channel.name.startswith(('ticket-', 'closed-')):
        await ctx.send("❌ This command can only be used in ticket channels.")
        return
    
    try:
        # Give user access to the ticket channel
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
        
    except Exception as e:
        print(f"❌ Error adding user: {e}")
        await ctx.send("❌ An error occurred while adding the user to the ticket.")
@bot.command(name='close')
async def close_ticket_command(ctx):
    """Closes the current ticket (command version)"""
    if not ctx.channel.name.startswith('ticket-'):
        await ctx.send("❌ This command can only be used in open ticket channels.")
        return
    
    try:
        # Rename channel to indicate closure
        new_name = f"closed-{ctx.channel.name.replace('ticket-', '')}"
        await ctx.channel.edit(name=new_name)
        
        # Remove access for non-admin users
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
        
    except Exception as e:
        print(f"❌ Error closing ticket: {e}")
        await ctx.send("❌ An error occurred while closing the ticket.")
@bot.command(name='delete')
async def delete_ticket_command(ctx):
    """Deletes the current ticket with transcript (Admin only)"""
    if not ctx.author.guild_permissions.administrator:
        await ctx.send("❌ Only administrators can delete tickets.")
        return
    
    if not ctx.channel.name.startswith(('ticket-', 'closed-')):
        await ctx.send("❌ This command can only be used in ticket channels.")
        return
    
    try:
        # Generate transcript before deletion
        transcript = await generate_transcript(ctx.channel)
        
        # Send transcript to archive channel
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
        
        # Warn before deletion
        await ctx.send("🗑️ Deleting ticket in 3 seconds...")
        await asyncio.sleep(3)
        await ctx.channel.delete()
        
    except Exception as e:
        print(f"❌ Error deleting ticket: {e}")
        await ctx.send("❌ An error occurred while deleting the ticket.")
# ============================================================================
# PRIVATE SERVER COMMANDS
# ============================================================================
@bot.command()
@admin_only()
async def gardenps(ctx):
    """Provides a private server link with cooldown tracking (Admin only)"""
    try:
        now = time.time()
        # Find available links (not used or past cooldown)
        available_links = [
            link for link in PRIVATE_SERVER_LINKS 
            if link not in used_links or now - used_links[link] > REFRESH_TIME
        ]
        if not available_links:
            await ctx.send("⏳ All private server links are in use. Please try again shortly.")
            return
        # Select random available link and mark as used
        chosen = random.choice(available_links)
        used_links[chosen] = now
        embed = discord.Embed(
            title="✅ Join the Private Server",
            description=(
                "Click the link below or copy it manually:\n"
                f"```{chosen}```\n"
                f"🔗 [Join Server]({chosen})"
            ),
            color=0x2ecc71
        )
        embed.set_footer(text=f"Link will refresh in {REFRESH_TIME // 60} minutes")
        
        await ctx.send(embed=embed)
        
    except Exception as e:
        print(f"❌ Error getting private server: {e}")
        await ctx.send("❌ An error occurred while getting the private server link.")
@bot.command()
@admin_only()
async def pslist(ctx):
    """Shows status of all private server links (Admin only)"""
    try:
        now = time.time()
        embed = discord.Embed(
            title="🖥️ Private Server Status",
            color=0x3498db
        )
        
        for i, link in enumerate(PRIVATE_SERVER_LINKS, 1):
            if link in used_links:
                time_left = max(0, REFRESH_TIME - (now - used_links[link]))
                status = f"❌ In use (Refresh in {int(time_left)}s)"
            else:
                status = "✅ Available"
            
            embed.add_field(
                name=f"Server {i}",
                value=f"{status}\n`{link}`",
                inline=False
            )
        
        await ctx.send(embed=embed)
        
    except Exception as e:
        print(f"❌ Error listing servers: {e}")
        await ctx.send("❌ An error occurred while listing private servers.")
# ============================================================================
# INFORMATION COMMANDS
# ============================================================================
@bot.command()
async def prices(ctx):
    """Fetches and displays prices from configured channel (Everyone)"""
    try:
        channel = bot.get_channel(PRICES_CHANNEL_ID)
        if not channel:
            await ctx.send("❌ Could not find the prices channel.")
            return
            
        # Fetch specific message containing prices
        message = await channel.fetch_message(PRICES_MESSAGE_ID)
        
        embed = discord.Embed(
            title="💰 Current Prices",
            description=message.content,
            color=0xffd700
        )
        
        await ctx.send(embed=embed)
        
    except discord.NotFound:
        await ctx.send("❌ Could not find the prices message.")
    except Exception as e:
        print(f"❌ Error fetching prices: {e}")
        await ctx.send("❌ Unable to fetch prices message.")
@bot.command()
async def payment(ctx):
    """Displays payment information and instructions (Everyone)"""
    try:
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
            name="__**━━ 💳 PAYPAL ━━**__",
            value=(
                "⚠️ **DO NOT PUT ANYTHING IN THE PAYMENT NOTE!**\n\n"
                "**PayPal Link:** **[Click Here](https://www.paypal.me/josephc2421)**\n"
            ),
            inline=False
        )
        embed.add_field(
            name="__**━━ 💸 CASHAPP ━━**__",
            value=(
                "⚠️ **WHEN PAYING:**\n"
                "➡️ **DO NOT PUT ANYTHING IN THE NOTE**\n"
                "➡️ **ONLY PUT YOUR TOTAL AMOUNT**\n\n"
                "**[CLICK HERE TO PAY VIA CASHAPP](https://cash.app/$bloxlymarket)**\n"
            ),
            inline=False
        )
        embed.add_field(
            name="__**━━ 🛒 WEBSITE STORE ━━**__",
            value=(
                "⚠️ **ONLY USE THE WEBSITE IF YOU DON'T HAVE OTHER PAYMENT OPTIONS**\n\n"
                "**[BloxlyMart Store](https://payhip.com/BloxlyMarket)**\n"
            ),
            inline=False
        )
        await ctx.send(embed=embed)
        
    except Exception as e:
        print(f"❌ Error showing payment info: {e}")
        await ctx.send("❌ An error occurred while showing payment information.")
@bot.command()
@admin_only()
async def cbverify(ctx):
    """Shows Candy Blossom verification steps (Admin only)"""
    try:
        embed = discord.Embed(
            title="🌸 CANDY BLOSSOM VERIFICATION STEPS",
            description=(
                "Please follow **ALL** of the steps below to verify your Candy Blossom account before proceeding:\n\n"
                "**1️⃣ Send a screenshot of the Candy Blossom account settings.**\n"
                "This should include the username and account info.\n\n"
                "**2️⃣ Send a screenshot of you logged into the account inside the game 'Grow a Garden'.**\n"
                "Make sure the **Candy Blossom tree** is clearly visible in the image.\n\n"
                "**3️⃣ Once both screenshots are sent, ping the seller(s) in this ticket.**\n"
                "Use `@wonder`, `@lemonade`, or your assigned seller's tag.\n\n"
                "**4️⃣ Please wait patiently for verification.** Once verified, you will be allowed to proceed with changing the email linked to the Candy Blossom account.\n\n"
                "⚠️ Make sure all screenshots are **clear and unedited.** Verification may be delayed if instructions are not followed properly."
            ),
            color=0x5cdb95
        )
        
        await ctx.send(embed=embed)
        
    except Exception as e:
        print(f"❌ Error showing verification: {e}")
        await ctx.send("❌ An error occurred while showing verification steps.")
@bot.command()
async def cmds(ctx):
    """Lists all available bot commands (Everyone)"""
    try:
        embed = discord.Embed(
            title="🤖 Available Commands",
            description="Here are all the commands you can use:",
            color=0x3498db
        )
        
        commands_list = [
            ("!setup", "Setup ticket system dropdown", "Admin only"),
            ("!add @user", "Add user to current ticket", "Everyone"),
            ("!close", "Close current ticket", "Everyone"),
            ("!delete", "Delete ticket with transcript", "Admin only"),
            ("!gardenps", "Get private server link", "Admin only"),
            ("!pslist", "View private server status", "Admin only"),
            ("!prices", "Show current prices", "Everyone"),
            ("!payment", "Show payment information", "Everyone"),
            ("!cbverify", "Candy Blossom verification steps", "Admin only"),
            ("!cmds", "Show this command list", "Everyone")
        ]
        
        for cmd, desc, perm in commands_list:
            embed.add_field(
                name=cmd,
                value=f"{desc}\n*{perm}*",
                inline=True
            )
        
        embed.set_footer(text="Use !setup to create the ticket dropdown")
        
        await ctx.send(embed=embed)
        
    except Exception as e:
        print(f"❌ Error showing commands: {e}")
        await ctx.send("❌ An error occurred while showing commands.")
# ============================================================================
# RUN THE BOT
# ============================================================================
if __name__ == "__main__":
    try:
        bot.run(TOKEN)
    except discord.LoginFailure:
        print("❌ ERROR: Invalid bot token provided.")
    except Exception as e:
        print(f"❌ ERROR: Failed to start bot: {e}")