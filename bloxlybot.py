import discord
import asyncio
import random
import time
from discord.ext import commands

# Replace this with your actual bot token
TOKEN = "YOUR_BOT_TOKEN"

intents = discord.Intents.all()
bot = commands.Bot(command_prefix='!', intents=intents)

# Channel and message IDs
VOUCHES_CHANNEL_ID = 1378129031202865162
ORDER_CHANNEL_ID = 1378128360278065358
PRICES_CHANNEL_ID = 1379768871191318548
PRICES_MESSAGE_ID = 1383300514485108787

# Private server links & refresh config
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

# Custom admin-only decorator
def admin_only():
    async def predicate(ctx):
        if ctx.author.guild_permissions.administrator:
            return True
        await ctx.send("❌ You don't have access to this command.")
        return False
    return commands.check(predicate)

# === Events ===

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

@bot.event
async def on_command_error(ctx, error):
    await ctx.send(f"⚠️ Error: `{str(error)}`")

# === Commands ===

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
            f"Click the link below or copy it manually:\n```{chosen}```\n🔗 [Join Server]({chosen})"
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
async def prices(ctx):
    channel = bot.get_channel(PRICES_CHANNEL_ID)
    if not channel:
        return await ctx.send("❌ Could not find the prices channel.")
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
            "Please be patient while your order is processed.\n\n"
            "---"
        ),
        color=0xff0000
    )

    embed.add_field(
        name="https://cdn.discordapp.com/emojis/1388958258559189137.webp?size=96 PAYPAL LINKS",
        value=(
            "**WONDER:** [Click Here](https://www.paypal.me/josephc2421)\n"
            "📌 **DO NOT PUT ANYTHING IN THE PAYMENT NOTE!**"
        ),
        inline=False
    )

    embed.add_field(name="\u200b", value="---", inline=False)

    embed.add_field(
        name="https://cdn.discordapp.com/emojis/1388957465474764950.webp?size=96 CASHAPP",
        value=(
            "[Click Here](https://cash.app/$bloxlymarket)\n\n"
            "**WHEN PAYING:**\n"
            "➡️ **DO NOT PUT ANYTHING IN THE NOTE**\n"
            "➡️ **ONLY PUT YOUR TOTAL AMOUNT**"
        ),
        inline=False
    )

    embed.add_field(name="\u200b", value="---", inline=False)

    embed.add_field(
        name="🛒 WEBSITE STORE",
        value="[BloxlyMart Store](https://payhip.com/BloxlyMarket)",
        inline=False
    )

    embed.add_field(
        name="⚠️ FINAL WARNINGS",
        value=(
            "• Orders WILL be delayed if instructions aren't followed.\n"
            "• Use only approved payment methods.\n"
            "• **Do NOT use Goods & Services.**\n"
            "• Include NO sensitive info in payment notes.\n"
            "• Double check seller tags before pinging."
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
        "!cmds - List all bot commands"
    ]
    await ctx.send("**Available Commands:**\n" + "\n".join(cmds_list))

# Background task to clear expired links
async def clean_used_links():
    while True:
        now = time.time()
        expired = [link for link in used_links if now - used_links[link] > REFRESH_TIME]
        for link in expired:
            del used_links[link]
        await asyncio.sleep(60)

bot.run(TOKEN)
