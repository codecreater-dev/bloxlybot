import io
import os
import discord
from discord.ext import commands, tasks
import random
import asyncio
import time

TOKEN = os.getenv("TOKEN")
user_points = {}

if not TOKEN:
    print("❌ ERROR: Bot token not found in environment variables.")
    exit(1)

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents)

# ====== CONFIG ======
PRIVATE_SERVER_LINKS = [
    "https://www.roblox.com/share?code=7cbd27e134dc14419dc6f59f0db4fae2&type=Server",
    "https://www.roblox.com/share?code=c06c4e3ceb7bb644bfd8af298eb18d25&type=Server",
    "https://www.roblox.com/share?code=1c22942037557d45a6437c8d9ce795ec&type=Server",
    "https://www.roblox.com/share?code=24d685f190d78d4a8fb56e16ae9c286f&type=Server",
    "https://www.roblox.com/share?code=64630bf5a8ac444bbf5cc45ef1a8141e&type=Server",
    "https://www.roblox.com/share?code=c78a76c177dad84bb7db98308c6b11ce&type=Server",
]
used_links = {}
REFRESH_TIME = 300  # 5 minutes
link_lock = asyncio.Lock()

VOUCHES_CHANNEL_ID      = 1378129031202865162
ORDER_CHANNEL_ID        = 1378128360278065358
PRICES_CHANNEL_ID       = 1379768871191318548
PRICES_MESSAGE_ID       = 1394163381442969630
STAFF_REWARDS_CHANNEL   = 1394342185637515385  # Channel for ticket embeds
STAFF_TICKETS_CATEGORY  = 1394578106127356036
SELLER_ROLE_ID          = 1383653061632983090
STAFF_ROLE_ID           = 1394346456546152528

# ====== HELPERS ======
def admin_only():
    async def predicate(ctx):
        if ctx.author.guild_permissions.administrator:
            return True
        await ctx.send("❌ You don't have access to this command.")
        return False
    return commands.check(predicate)

# ====== EVENTS ======
@bot.event
async def on_ready():
    print(f'✅ Bot is online as {bot.user} (ID: {bot.user.id})')
    clean_used_links.start()
    await _refresh_ticket_embeds()

# ====== STARTUP TICKET EMBEDS ======
async def _refresh_ticket_embeds():
    channel = bot.get_channel(STAFF_REWARDS_CHANNEL)
    if not channel:
        return

    # delete previous bot‐sent embeds
    async for msg in channel.history(limit=100):
        if msg.author == bot.user and msg.embeds:
            try:
                await msg.delete()
            except discord.Forbidden:
                pass

    # send new ticket embeds
    await channel.send(
        embed=discord.Embed(
            title="🎯 Claim Points",
            description="Click the button below to open a ticket and claim points.",
            color=0x2ecc71
        ),
        view=ClaimButton()
    )
    await channel.send(
        embed=discord.Embed(
            title="📷 Proof of Points",
            description="Submit image proof or refer a customer in your ticket.",
            color=0x3498db
        ),
        view=ProofButton()
    )
    await channel.send(
        embed=discord.Embed(
            title="📦 Stock (Sellers Only)",
            description="Only sellers can open stock tickets.",
            color=0x95a5a6
        ),
        view=StockButton()
    )
    await channel.send(
        embed=discord.Embed(
            title="🛠️ Support / Ban Appeal",
            description="Open this ticket for bans, kicks, or help.",
            color=0xe74c3c
        ),
        view=SupportButton()
    )

# ====== TASK ======
@tasks.loop(seconds=60)
async def clean_used_links():
    now = time.time()
    for link in list(used_links):
        if now - used_links[link] > REFRESH_TIME:
            del used_links[link]

# ====== COMMANDS ======
@bot.command()
@admin_only()
async def gardenps(ctx):
    now = time.time()
    async with link_lock:
        available = [
            link for link in PRIVATE_SERVER_LINKS
            if link not in used_links or now - used_links[link] > REFRESH_TIME
        ]
        if not available:
            await ctx.send("⏳ All private server links are in use. Please try again shortly.")
            return
        chosen = random.choice(available)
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
@admin_only()
async def prices(ctx):
    channel = bot.get_channel(PRICES_CHANNEL_ID)
    if not channel:
        await ctx.send("❌ Could not find the prices channel.")
        return
    try:
        message = await channel.fetch_message(PRICES_MESSAGE_ID)
        await ctx.send(message.content)
    except discord.Forbidden:
        await ctx.send("❌ Missing permissions to fetch prices.")
    except:
        await ctx.send("❌ Unable to fetch prices message.")

@bot.command()
@admin_only()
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
        value="⚠️ **DO NOT PUT ANYTHING IN THE PAYMENT NOTE!**\n\n**[Click Here](https://www.paypal.me/josephc2421)**",
        inline=False
    )
    embed.add_field(
        name="__**━━ <:cashapp:1388957465474764950> CASHAPP ━━**__",
        value="⚠️ **ONLY PUT YOUR TOTAL AMOUNT**\n\n**[Click Here](https://cash.app/$bloxlymarket)**",
        inline=False
    )
    embed.add_field(
        name="__**━━ 🛒 WEBSITE STORE ━━**__",
        value="⚠️ **ONLY USE IF NO OTHER PAYMENT OPTIONS**\n\n**[BloxlyMart Store](https://payhip.com/BloxlyMarket)**",
        inline=False
    )
    await ctx.send(embed=embed)

@bot.command()
@admin_only()
async def cbverify(ctx):
    embed = discord.Embed(
        title="CANDY BLOSSOM VERIFICATION STEPS",
        description=(
            "1️⃣ Send a screenshot of the Candy Blossom account settings.\n"
            "2️⃣ Send a screenshot inside 'Grow a Garden'.\n"
            "3️⃣ Ping your seller (`@wonder` / `@lemonade`).\n"
            "4️⃣ Wait for verification."
        ),
        color=0x5cdb95
    )
    await ctx.send(embed=embed)

@bot.command()
async def cmds(ctx):
    cmds_list = [
        "!gardenps", "!pslist", "!prices", "!payment", "!cbverify"
    ]
    await ctx.send("**Available Commands (admin-only marked):**\n" +
                   "\n".join(f"{c} {'(admin)' if c != '!cmds' else ''}" for c in cmds_list) +
                   "\n!cmds")

# ====== TICKET CREATION / TRANSCRIPT ======
async def create_ticket_channel(interaction: discord.Interaction, ticket_type: str):
    guild = interaction.guild
    category = discord.utils.get(guild.categories, id=STAFF_TICKETS_CATEGORY)
    if not category:
        return await interaction.response.send_message("❌ Ticket category not found.", ephemeral=True)

    staff_role = discord.utils.get(guild.roles, id=STAFF_ROLE_ID)
    if not staff_role:
        return await interaction.response.send_message("❌ Staff role not found.", ephemeral=True)

    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        interaction.user: discord.PermissionOverwrite(view_channel=True),
        staff_role: discord.PermissionOverwrite(view_channel=True)
    }

    if ticket_type == "stock":
        seller_role = discord.utils.get(guild.roles, id=SELLER_ROLE_ID)
        if not seller_role:
            return await interaction.response.send_message("❌ Seller role not found.", ephemeral=True)
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True),
            seller_role: discord.PermissionOverwrite(view_channel=True)
        }

    channel = await guild.create_text_channel(name=f"{interaction.user.name.lower()}-{ticket_type}", category=category, overwrites=overwrites)
    await interaction.response.send_message(f"✅ Ticket created: {channel.mention}", ephemeral=True)

    # ... (rest of claim/proof/support logic unchanged) ...

# (PointDropdown, PointConfirmButtons, ClaimButton, ProofButton, StockButton, SupportButton classes go here)
# (delete, points, add commands go here, unchanged)

bot.run(TOKEN)
