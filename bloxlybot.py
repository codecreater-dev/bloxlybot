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

# ========== CONFIG ==========
TOKEN = "YOUR_BOT_TOKEN"
SELLER_ROLE_ID = 1383653061632983090
STAFF_ROLE_ID = 1394346456546152528
STAFF_REWARDS_CHANNEL = 1394342185637515385
STAFF_TICKETS_CATEGORY = 1394578106127356036
CLAIM_MESSAGE_ID = 1394370483545309234
intents = discord.Intents.all()
intents = discord.Intents.default()
intents.members = True
intents.message_content = True
user_points = {}
bot = commands.Bot(command_prefix='!', intents=intents)

PRIVATE_SERVER_LINKS = [
    "https://www.roblox.com/share?code=a1103eed2b8d794197bdeb3c4503d788&type=Server",
    "https://www.roblox.com/share?code=f4b1cf9111da8b48a47a0b7d8fe58556&type=Server",
    "https://www.roblox.com/share?code=e800adb6908c9646bcdf7a2dcb8764b5&type=Server",
    "https://www.roblox.com/share?code=c3139e2f1fe9e34fabf2d7ee1122bd5b&type=Server",
    "https://www.roblox.com/share?code=5d4a7b240ee621499b4082b305c8bff4&type=Server",
    "https://www.roblox.com/share?code=ef081ea38ae9984cba1312ba2f5bd354&type=Server",
]

used_links = {}
REFRESH_TIME = 300  # 5 minutes

VOUCHES_CHANNEL_ID = 1378129031202865162
ORDER_CHANNEL_ID = 1378128360278065358
PRICES_CHANNEL_ID = 1379768871191318548
PRICES_MESSAGE_ID = 1394163381442969630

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
            "**Paypal:** **[Click Here](https://www.paypal.me/josephc2421)**\n"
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

# ========== CREATE TICKET ==========
async def create_ticket(interaction, type_name):
    guild = interaction.guild
    category = guild.get_channel(STAFF_TICKETS_CATEGORY)
    name = f"{interaction.user.name.lower()}-{type_name.lower()}"
    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True),
        get(guild.roles, id=STAFF_ROLE_ID): discord.PermissionOverwrite(view_channel=True, send_messages=True)
    }
    chan = await guild.create_text_channel(name, category=category, overwrites=overwrites)
    await interaction.response.send_message(f"✅ Ticket created: {chan.mention}", ephemeral=True)
    return chan

# ========== BUTTON VIEW ==========
class TicketTypeMenu(discord.ui.View):
    def __init__(self, author):
        super().__init__(timeout=None)
        self.author = author

    @discord.ui.button(label="Claim Points", style=discord.ButtonStyle.green)
    async def claim(self, button, interaction):
        if interaction.user != self.author:
            return await interaction.response.send_message("This isn't your menu.", ephemeral=True)
        chan = await create_ticket(interaction, "claim")
        msg = await bot.get_channel(STAFF_REWARDS_CHANNEL).fetch_message(CLAIM_MESSAGE_ID)
        await chan.send(f"**<@&{SELLER_ROLE_ID}>**, **<@{interaction.user.id}> has claimed points!**")
        if msg.embeds:
            await chan.send(embed=msg.embeds[0])

    @discord.ui.button(label="Proof of Points", style=discord.ButtonStyle.blurple)
    async def proof(self, button, interaction):
        if interaction.user != self.author:
            return await interaction.response.send_message("This isn't your menu.", ephemeral=True)
        chan = await create_ticket(interaction, "proof")
        await chan.send(f"**{interaction.user.mention}**, send image proof or add customer here to confirm.")
        await chan.send("Select the number of points to verify:", view=PointSelectMenu(interaction.user.id))

# ========== DROPDOWN ==========
class PointSelectMenu(discord.ui.View):
    def __init__(self, user_id):
        super().__init__(timeout=None)
        self.user_id = user_id
        options = [discord.SelectOption(label=str(i), value=str(i)) for i in range(1, 11)]
        self.select = discord.ui.Select(placeholder="Select points", options=options)
        self.select.callback = self.on_select
        self.add_item(self.select)

    async def on_select(self, interaction):
        if interaction.user.id != self.user_id:
            return await interaction.response.send_message("Only the ticket creator can choose.", ephemeral=True)
        selected = int(self.select.values[0])
        await interaction.response.send_message("Waiting for admin confirmation...", view=PointConfirmButtons(self.user_id, selected))

# ========== CONFIRM / DENY ==========
class PointConfirmButtons(discord.ui.View):
    def __init__(self, user_id, value):
        super().__init__(timeout=None)
        self.user_id = user_id
        self.value = value

    @discord.ui.button(label="Confirm", style=discord.ButtonStyle.green)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("Admins only.", ephemeral=True)
        user_points[self.user_id] = user_points.get(self.user_id, 0) + self.value
        await interaction.response.send_message(f"✅ Confirmed! Added {self.value} points.")

    @discord.ui.button(label="Deny", style=discord.ButtonStyle.red)
    async def deny(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("Admins only.", ephemeral=True)
        await interaction.response.send_message("❌ Denied.")

# ========== COMMANDS ==========

@bot.command()
async def ticket(ctx):
    """Opens a dropdown to create a point-related ticket."""
    view = TicketTypeMenu(ctx.author)
    await ctx.send("Select your ticket type:", view=view)

@bot.command()
async def points(ctx, user: discord.Member = None):
    """Staff-only command to check a user's total confirmed points."""
    if STAFF_ROLE_ID not in [role.id for role in ctx.author.roles]:
        return await ctx.send("❌ You do not have permission to use this.")
    target = user or ctx.author
    total = user_points.get(target.id, 0)
    await ctx.send(f"**{target.mention}** has **{total}** points.")

# ========== ON_READY ==========
@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user} (ID: {bot.user.id})")
    bot.add_view(TicketTypeMenu(bot.user))  # For persistent views

bot.run(TOKEN)