import os
import discord
from discord.ext import commands
import random
import asyncio
import time

TOKEN = os.getenv("TOKEN")  # Make sure your bot token is set as env var TOKEN
if not TOKEN:
    print("❌ ERROR: Bot token not found in environment variables.")
    exit(1)

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents)

# === Private server links ===
PRIVATE_SERVER_LINKS = [
    "https://www.roblox.com/share?code=424aed961ebc7b408314f988ab972c83&type=Server",
    "https://www.roblox.com/share?code=069cfe93de249e43b7418a5f5a2b6e47&type=Server",
    "https://www.roblox.com/share?code=d764f58b7fb07b45a4082f42f91e4cea&type=Server",
    "https://www.roblox.com/share?code=75f1868a53b6494a8c83b13f680da795&type=Server",
    "https://www.roblox.com/share?code=80ce6fdc2f01554fb45a3971f23e65bf&type=Server",
    "https://www.roblox.com/share?code=7078cd67eca6cb409d3085592ddc8115&type=Server",
]
used_links = {}
REFRESH_TIME = 330  # 5m30s until link reuse allowed

# === Invite tracking ===
guild_invites = {}
inviter_of = {}
left_users = {}

# === Channels & Roles ===
WELCOME_CHANNEL_ID = 1378128360278065358  # Replace with your channel for welcomes and vouches
VOUCHES_PING_TARGET = "<@&ROLE_OR_USER_ID>"  # Replace with role/user ID to ping on join

# --- Bot Events ---

@bot.event
async def on_ready():
    print(f'✅ Bot online as {bot.user} (ID: {bot.user.id})')
    # Cache invites for all guilds on startup
    for guild in bot.guilds:
        invites = await guild.invites()
        guild_invites[guild.id] = invites
    print('✅ Cached invites for all guilds.')

@bot.event
async def on_member_join(member):
    guild = member.guild

    # Invite tracking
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

    # Welcome message
    channel = bot.get_channel(WELCOME_CHANNEL_ID)
    if channel:
        # Welcome message (auto-delete after 5s)
        welcome_msg = await channel.send(
            f"✨ **Welcome, {member.mention}!** ✨\n"
            "**Buy Pets / Request Our Services Here!** 🛒🌸"
        )
        await asyncio.sleep(5)
        await welcome_msg.delete()

        # Vouches ping on join (auto-delete after 5s)
        vouch_msg = await channel.send(
            f"{VOUCHES_PING_TARGET} {member.mention}, check out our vouches!"
        )
        await asyncio.sleep(5)
        await vouch_msg.delete()

@bot.event
async def on_member_remove(member):
    inviter_id = inviter_of.get(member.id)
    inviter = member.guild.get_member(inviter_id) if inviter_id else None
    inviter_name = inviter.display_name if inviter else "Unknown"
    left_users[member.display_name] = inviter_name
    print(f'{member.display_name} left the server. Invited by: {inviter_name}')

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    # Auto-react ❤️ in a specific channel
    TARGET_CHANNEL_ID = 1378129031202865162
    if message.channel.id == TARGET_CHANNEL_ID:
        try:
            await message.add_reaction("❤️")
        except (discord.Forbidden, discord.HTTPException):
            pass

    await bot.process_commands(message)

# --- Helper async task ---

async def free_link_after_delay(link, delay_seconds):
    await asyncio.sleep(delay_seconds)
    if link in used_links:
        used_links.pop(link)
        print(f'♻️ Link freed for reuse: {link}')

# --- Commands ---

@bot.command()
async def gardenps(ctx):
    current_time = time.time()
    expired = [link for link, expire in used_links.items() if expire <= current_time]
    for link in expired:
        used_links.pop(link)

    available_links = [link for link in PRIVATE_SERVER_LINKS if link not in used_links]
    if not available_links:
        await ctx.send("❗ All private server links have been used. Please contact the admin for more.")
        return

    chosen_link = random.choice(available_links)
    used_links[chosen_link] = current_time + REFRESH_TIME
    await ctx.send(f"**Join The PS Link Below:**\n{chosen_link}")
    bot.loop.create_task(free_link_after_delay(chosen_link, REFRESH_TIME))

@bot.command()
async def pslist(ctx):
    current_time = time.time()
    if not used_links:
        await ctx.send("✅ No private server links are currently in use.")
        return

    msg_lines = ["🔒 **Used Private Server Links:**"]
    for link, expire_time in used_links.items():
        remaining = int(expire_time - current_time)
        if remaining < 0:
            remaining = 0
        msg_lines.append(f"- {link} — refreshes in {remaining} seconds")

    await ctx.send("\n".join(msg_lines))

@bot.command()
async def prices(ctx):
    CHANNEL_ID = 1379768871191318548
    MESSAGE_ID = 1383300514485108787

    channel = bot.get_channel(CHANNEL_ID)
    if channel is None:
        await ctx.send("❗ Could not find the channel.")
        return

    try:
        msg = await channel.fetch_message(MESSAGE_ID)
        await ctx.send(f"**Prices:**\n{msg.content}")
    except discord.NotFound:
        await ctx.send("❗ Message not found.")
    except discord.Forbidden:
        await ctx.send("❗ Missing permissions to read the channel or message.")
    except discord.HTTPException as e:
        await ctx.send(f"❗ Failed to fetch the message. ({e})")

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
        name="PAYPAL LINKS",
        value=(
            "**WONDER:** [CLICK HERE](https://www.paypal.me/josephc2421)\n\n"
            "**LEMONADE:** [CLICK HERE](https://www.paypal.me/lllemonade)\n\n"
            "**TREE:** [CLICK HERE](https://www.paypal.me/KevinNguyen72471)"
        ),
        inline=False
    )
    embed.add_field(name="\u200b", value="\u200b", inline=False)
    embed.add_field(
        name="WEBSITE STORE",
        value="[BLOXLYMART STORE](https://payhip.com/BloxlyMarket)",
        inline=False
    )
    embed.add_field(name="\u200b", value="\u200b", inline=False)
    embed.add_field(
        name="CASHAPP",
        value=(
            "[CASHAPP LINK](https://cash.app/$bloxlymarket)\n\n"
            "**WHEN PAYING, DO NOT PUT THE ITEM NAME.**\n"
            "➡️ **INSTEAD, PUT YOUR NAME, TICKET NUMBER, OR ROBLOX USERNAME**"
        ),
        inline=False
    )
    await ctx.send(embed=embed)

@bot.command(name='cbverify')
async def cb_verify(ctx):
    embed = discord.Embed(
        title="CANDY BLOSSOM VERIFICATION STEPS",
        description=(
            "Please follow **ALL** of the steps below to verify your Candy Blossom account before proceeding:\n\n"
            "1. Send a picture of the Candy Blossom account settings.\n"
            "2. Take a screenshot of you logged into the account in a game of Grow a Garden with the Candy Blossom tree in the picture.\n"
            "3. Ping the sellers after it is finished.\n"
            "4. Wait for verification and you can proceed in the ticket to change the email of the Candy Blossom account."
        ),
        color=0x5cdb95  # Soft green tone
    )
    await ctx.send(embed=embed)


@bot.command(name='whoinvited')
async def who_invited(ctx, *, member_name: str = None):
    member = None
    if member_name:
        # Search member by name
        member = discord.utils.find(lambda m: m.display_name.lower() == member_name.lower(), ctx.guild.members)
    else:
        member = ctx.author

    if member is None:
        await ctx.send("❗ Member not found.")
        return

    inviter_id = inviter_of.get(member.id)
    if inviter_id:
        inviter = ctx.guild.get_member(inviter_id)
        if inviter:
            await ctx.send(f"👤 {member.display_name} was invited by **{inviter.display_name}**.")
        else:
            await ctx.send(f"👤 {member.display_name} was invited by someone who has left the server.")
    else:
        await ctx.send(f"👤 No invite data for {member.display_name}.")

@bot.command(name='leavers')
async def leavers(ctx):
    if not left_users:
        await ctx.send("❗ No leaver data available.")
        return

    lines = ["👋 **Users who have left and their inviters:**"]
    for leaver, inviter in left_users.items():
        lines.append(f"- {leaver} was invited by {inviter}")

    await ctx.send("\n".join(lines))

# --- Test commands for dev/testing ---

@bot.command()
async def testgardenps(ctx):
    await ctx.invoke(bot.get_command('gardenps'))

@bot.command()
async def testpslist(ctx):
    await ctx.invoke(bot.get_command('pslist'))

@bot.command()
async def testprices(ctx):
    await ctx.invoke(bot.get_command('prices'))

@bot.command()
async def testpayment(ctx):
    await ctx.invoke(bot.get_command('payment'))

@bot.command()
async def testcbverify(ctx):
    await ctx.invoke(bot.get_command('cbverify'))

@bot.command()
async def testwhoinvited(ctx):
    await ctx.invoke(bot.get_command('whoinvited'))

@bot.command()
async def testleavers(ctx):
    await ctx.invoke(bot.get_command('leavers'))

@bot.command()
async def testvouchesping(ctx):
    channel = bot.get_channel(WELCOME_CHANNEL_ID)
    if channel is None:
        await ctx.send("❗ Channel not found.")
        return

    # Ping command user dynamically
    ping_target = ctx.author.mention
    msg = await channel.send(f"{ping_target} This is a test vouches ping!")
    await asyncio.sleep(5)
    await msg.delete()
    await ctx.send("✅ Test vouches ping sent and deleted.")

@bot.command()
async def cmds(ctx):
    cmds_list = [
        "!gardenps", "!pslist", "!prices", "!payment", "!cbverify",
        "!whoinvited", "!leavers",
        "!testgardenps", "!testpslist", "!testprices", "!testpayment",
        "!testcbverify", "!testwhoinvited", "!testleavers", "!testvouchesping"
    ]
    await ctx.send("**Available commands:**\n" + "\n".join(cmds_list))

# --- Run bot ---
bot.run(TOKEN)
