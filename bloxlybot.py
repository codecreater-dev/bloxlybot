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

PRIVATE_SERVER_LINKS = [
    "https://www.roblox.com/share?code=424aed961ebc7b408314f988ab972c83&type=Server",
    "https://www.roblox.com/share?code=069cfe93de249e43b7418a5f5a2b6e47&type=Server",
    "https://www.roblox.com/share?code=d764f58b7fb07b45a4082f42f91e4cea&type=Server",
    "https://www.roblox.com/share?code=75f1868a53b6494a8c83b13f680da795&type=Server",
    "https://www.roblox.com/share?code=80ce6fdc2f01554fb45a3971f23e65bf&type=Server",
    "https://www.roblox.com/share?code=7078cd67eca6cb409d3085592ddc8115&type=Server",
]

used_links = {}
REFRESH_TIME = 300  # 5 minutes

VOUCHES_CHANNEL_ID = 1378129031202865162
ORDER_CHANNEL_ID = 1378128360278065358

PRICES_CHANNEL_ID = 1379768871191318548
PRICES_MESSAGE_ID = 1383300514485108787

guild_invites = {}
inviter_of = {}

@bot.event
async def on_ready():
    print(f'✅ Bot is online as {bot.user} (ID: {bot.user.id})')
    for guild in bot.guilds:
        invites = await guild.invites()
        guild_invites[guild.id] = invites
    print('✅ Cached invites for all guilds.')
    bot.loop.create_task(clean_used_links())

@bot.event
async def on_member_join(member):
    vouch_channel = bot.get_channel(VOUCHES_CHANNEL_ID)
    order_channel = bot.get_channel(ORDER_CHANNEL_ID)

    # Send order message first, then vouches message, both pinging the new user with jazz emojis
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
        # payment and prices commands are open to everyone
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
        description=f"Click the link below or copy it manually:\n```{chosen}```",
        color=0x00ff99
    )
    embed.add_field(name="🔗 Click Here to Join", value=f"[Join Server]({chosen})", inline=False)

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
        msg = await channel.fetch_message(PRICES_MESSAGE_ID)
        await ctx.send(msg.content)
    except Exception:
        await ctx.send("❌ Could not retrieve the prices message.")

@bot.command()
async def payment(ctx):
    embed = discord.Embed(
        title="PAYMENT INFORMATION",
        description=(
            "**IMPORTANT NOTICE**\n\n"
            "**ALL PAYMENTS MUST BE SENT AS 'FRIENDS & FAMILY'.**\n"
            "**IF YOU SEND AS 'GOODS & SERVICES', YOUR ORDER WILL NOT BE FILLED. NO EXCEPTIONS.**\n\n"
            "➡️ **AFTER PAYING, PING THE SELLER IN THIS CHANNEL.**\n"
            "**PLEASE BE PATIENT** while your order is processed."
        ),
        color=0xff0000
    )
    embed.add_field(
        name="<:paypal:1388958258559189137> PAYPAL LINKS",
        value=(
            "**WONDER:** [CLICK HERE](https://www.paypal.me/josephc2421)\n"
            "**LEMONADE:** [CLICK HERE](https://www.paypal.me/lllemonade)\n"
            "**TREE:** [CLICK HERE](https://www.paypal.me/KevinNguyen72471)"
        ),
        inline=False
    )
    embed.add_field(
        name=":bloxlymart: WEBSITE STORE",
        value="[BLOXLYMART STORE](https://payhip.com/BloxlyMarket)",
        inline=False
    )
    embed.add_field(
        name="<:cashapp:1388957465474764950> CASHAPP",
        value=(
            "[CASHAPP LINK](https://cash.app/$bloxlymarket)\n\n"
            "**WHEN PAYING, DO NOT PUT THE ITEM NAME.**\n"
            "➡️ **INSTEAD, PUT YOUR NAME, TICKET NUMBER, OR ROBLOX USERNAME**"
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
        "!prices - View prices message",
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
