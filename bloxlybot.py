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

TICKET_CATEGORY_ID = 1378491378518200394  # Your ticket category ID
ARCHIVE_CHANNEL_ID = 1386706251030855740  # Ticket archive channel ID

# --- Modal for ticket creation ---
class TicketModal(discord.ui.Modal, title="Open a Ticket"):
    reason = discord.ui.TextInput(
        label="Product/Service Request", 
        placeholder="Specify product / service", 
        required=True
    )
    payment = discord.ui.TextInput(
        label="Payment Options", 
        placeholder="PayPal, Robux, CashApp etc.",  # Updated here
        required=False
    )
    verify = discord.ui.TextInput(
        label="Verification Username/Email", 
        placeholder="Username / Email", 
        required=False
    )

    async def on_submit(self, interaction: discord.Interaction):
        user = interaction.user
        guild = interaction.guild
        category = discord.utils.get(guild.categories, id=TICKET_CATEGORY_ID)

        # Clean channel name from reason, max length 20
        name = self.reason.value.lower().replace(" ", "-")[:20]
        channel_name = f"ticket-{name}"

        # Check if channel with same name exists
        existing = discord.utils.get(guild.channels, name=channel_name)
        if existing:
            await interaction.response.send_message(
                f"⚠️ You already have an open ticket: {existing.mention}", ephemeral=True
            )
            return

        # Create ticket channel
        ticket_channel = await guild.create_text_channel(name=channel_name, category=category)

        # Set permissions: hide for everyone except ticket creator and admins
        await ticket_channel.set_permissions(guild.default_role, view_channel=False)
        await ticket_channel.set_permissions(user, view_channel=True, send_messages=True, attach_files=True, embed_links=True)

        # Allow admins to view/send
        for member in guild.members:
            if member.guild_permissions.administrator:
                await ticket_channel.set_permissions(member, view_channel=True, send_messages=True)

        # Send embed with info in ticket channel
        embed = discord.Embed(
            title="New Ticket Created",
            description=f"**Opened by:** {user.mention}",
            color=0x00ff90
        )
        embed.add_field(name="Reason", value=self.reason.value, inline=False)
        embed.add_field(name="Payment", value=self.payment.value or "N/A", inline=True)
        embed.add_field(name="Verification", value=self.verify.value or "N/A", inline=True)

        await ticket_channel.send(content=f"{user.mention}", embed=embed, view=CloseButtons())

        # Send instruction message
        instruction_msg = (
            "**# Use `!prices` to check prices**\n"
            "**# Use `!payment` for payment instructions**\n\n"
            f"{user.mention} please run the commands above or ping the sellers."
        )
        await ticket_channel.send(instruction_msg)

        # Respond to user and direct them to the channel
        await interaction.response.send_message(
            f"✅ Ticket created: {ticket_channel.mention}", ephemeral=True
        )


# --- Dropdown for ticket type selection ---
class TicketDropdown(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="Shop", description="Open a shop ticket"),
            discord.SelectOption(label="Support", description="Get help or middleman service"),
        ]
        super().__init__(placeholder="Select a ticket type...", options=options, min_values=1, max_values=1)

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.send_modal(TicketModal())

class TicketDropdownView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketDropdown())

async def send_ticket_dropdown(channel):
    embed = discord.Embed(
        title="Create a Ticket",
        description="Select an option below to open a ticket.",
        color=0x3498db
    )
    await channel.send(embed=embed, view=TicketDropdownView())


# --- Close & Delete Buttons ---
class CloseButtons(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Close Ticket", style=discord.ButtonStyle.red)
    async def close(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ You don't have permission to close this ticket.", ephemeral=True)
            return

        # Lock the ticket channel
        await interaction.channel.set_permissions(interaction.guild.default_role, view_channel=False)
        await interaction.response.send_message(f"🔒 Ticket closed by {interaction.user.mention}.", ephemeral=False)

        # Send Delete button view
        await interaction.channel.send(view=DeleteButtons())

class DeleteButtons(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Delete Ticket", style=discord.ButtonStyle.danger)
    async def delete(self, interaction: discord.Interaction, button: discord.ui.Button):
        transcript = await generate_transcript(interaction.channel)
        archive_channel = interaction.guild.get_channel(ARCHIVE_CHANNEL_ID)
        if archive_channel:
            await archive_channel.send(
                file=discord.File(fp=transcript, filename=f"{interaction.channel.name}-transcript.txt")
            )
        await interaction.channel.delete()


# --- Transcript generator ---
async def generate_transcript(channel: discord.TextChannel):
    transcript = io.StringIO()
    async for message in channel.history(limit=1000, oldest_first=True):
        timestamp = message.created_at.strftime('%Y-%m-%d %H:%M:%S')
        author = f"{message.author.name}#{message.author.discriminator}"
        content = message.content
        transcript.write(f"[{timestamp}] {author}: {content}\n")

    transcript.seek(0)
    return transcript


# --- Commands ---

@bot.command()
@commands.has_permissions(administrator=True)
async def close(ctx):
    await ctx.send("🔒 Ticket will be closed.", view=DeleteButtons())
    await ctx.channel.set_permissions(ctx.guild.default_role, view_channel=False)


@bot.command()
@commands.has_permissions(administrator=True)
async def add(ctx, member: discord.Member):
    """Add a user to the ticket channel."""
    channel = ctx.channel
    await channel.set_permissions(member, view_channel=True, send_messages=True, attach_files=True, embed_links=True)
    await ctx.send(f"✅ {member.mention} has been added to the ticket.")


# --- Bot startup ---
@bot.event
async def on_ready():
    print(f'✅ Bot is online as {bot.user} (ID: {bot.user.id})')

    # Send the ticket dropdown to a specific channel on startup
    channel = bot.get_channel(TICKET_CATEGORY_ID)  # You can replace this with your ticket creation channel if different
    if channel:
        await send_ticket_dropdown(channel)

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
        message = await channel.fetch_message(PRICES_MESSAGE_ID)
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
            "**WONDER:** **[Click Here](https://www.paypal.me/josephc2421)**\n"
            "**LEMONADE:** **[Click Here](https://www.paypal.me/lllemonade)**\n"
            "**TREE:** **[Click Here](https://www.paypal.me/KevinNguyen72471)**\n\u200b"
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
@admin_only()
async def cbverify(ctx):
    embed = discord.Embed(
        title="CANDY BLOSSOM VERIFICATION STEPS",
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
