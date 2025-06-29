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
REFRESH_TIME = 330  # 5 minutes 30 seconds

JOIN_CHANNEL_ID = 1378129031202865162
VOUCHES_CHANNEL_ID = 1378129031202865162
ORDER_CHANNEL_ID = 1378128360278065358

guild_invites = {}
inviter_of = {}

@bot.event
async def on_ready():
    print(f'✅ Bot is online as {bot.user} (ID: {bot.user.id})')
    for guild in bot.guilds:
        invites = await guild.invites()
        guild_invites[guild.id] = invites
    print('✅ Cached invites for all guilds.')

@bot.event
async def on_member_join(member):
    guild = member.guild
    before_invites = guild_invites.get(guild.id, [])
    after_invites = await guild.invites()
    guild_invites[guild.id] = after_invites

    used_invite = None
    for before_inv in before_invites:
        after_inv = discord.utils.get(after_invites, code=before_inv.code)
        if after_inv and after_inv.uses > before_inv.uses:
            used_invite = after_inv
            break

    if used_invite:
        inviter_of[member.id] = used_invite.inviter.id
        print(f'{member} was invited by {used_invite.inviter}')
    else:
        print(f'{member} joined but invite could not be determined.')

    vouch_channel = bot.get_channel(VOUCHES_CHANNEL_ID)
    order_channel = bot.get_channel(ORDER_CHANNEL_ID)

    if vouch_channel:
        vouch_msg = await vouch_channel.send(f"{member.mention} Check Out Our Reputable Photo Vouches Here!")
        await asyncio.sleep(5)
        await vouch_msg.delete()

    if order_channel:
        order_msg = await order_channel.send(f"{member.mention} Purchase Pets/ Request Our Services Here!")
        await asyncio.sleep(5)
        await order_msg.delete()

@bot.command(name='testvouchesping')
@commands.has_permissions(administrator=True)
async def test_vouches_ping(ctx):
    channel = bot.get_channel(VOUCHES_CHANNEL_ID)
    if not channel:
        await ctx.send("❗ Vouches channel not found.")
        return
    msg = await channel.send(f"{ctx.author.mention} Check Out Our Reputable Photo Vouches Here! *(Test)*")
    await asyncio.sleep(5)
    await msg.delete()
    await ctx.send("✅ Test vouches ping sent and deleted.")

@bot.command(name='testjoin')
async def test_join(ctx):
    channel = bot.get_channel(ORDER_CHANNEL_ID)
    if not channel:
        await ctx.send("❗ Order channel not found.")
        return
    msg = await channel.send(f"{ctx.author.mention} Purchase Pets/ Request Our Services Here! *(Test)*")
    await asyncio.sleep(5)
    await msg.delete()
    await ctx.send("✅ Test join message sent and deleted.")

@bot.command(name='payment')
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
        name="PAYPAL LINKS",
        value=(
            "**WONDER:** [CLICK HERE](https://www.paypal.me/josephc2421)\n\n"
            "**LEMONADE:** [CLICK HERE](https://www.paypal.me/lllemonade)\n\n"
            "**TREE:** [CLICK HERE](https://www.paypal.me/KevinNguyen72471)"
        ),
        inline=False
    )

    embed.add_field(
        name="CASHAPP",
        value=(
            "[CASHAPP LINK](https://cash.app/$bloxlymarket)\n\n"
            "**WHEN PAYING, DO NOT PUT THE ITEM NAME.**\n"
            "➡️ **INSTEAD, PUT YOUR NAME, TICKET NUMBER, OR ROBLOX USERNAME**"
        ),
        inline=False
    )

    embed.add_field(
        name="WEBSITE STORE",
        value="[BLOXLYMART STORE](https://payhip.com/BloxlyMarket)",
        inline=False
    )

    await ctx.send(embed=embed)

@bot.command(name='cbverify')
async def cb_verify(ctx):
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
