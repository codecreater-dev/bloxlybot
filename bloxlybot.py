import os
import discord
from discord.ext import commands, tasks
import asyncio
import time
import random
import re

# ---------------- CONFIG ----------------
TOKEN = os.getenv("TOKEN")
if not TOKEN:
    print("❌ Bot token not found")
    exit(1)

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# Channels & Roles
VOUCHES_CHANNEL_ID = 1378129031202865162
ORDER_CHANNEL_ID = 1378128360278065358
PRICES_CHANNEL_ID = 1379768871191318548
PRICES_MESSAGE_ID = 1403862540647268363
TICKET_CATEGORY_ID = 1378491378518200394
VERIFIED_ROLE_ID = 1378477855532519504

# Private server links
PRIVATE_SERVER_LINKS = [
    "https://www.roblox.com/share?code=7cbd27e134dc14419dc6f59f0db4fae2&type=Server",
    "https://www.roblox.com/share?code=1c22942037557d45a6437c8d9ce795ec&type=Server",
    "https://www.roblox.com/share?code=64630bf5a8ac444bbf5cc45ef1a8141e&type=Server",
    "https://www.roblox.com/share?code=24d685f190d78d4a8fb56e16ae9c286f&type=Server",
    "https://www.roblox.com/share?code=c78a76c177dad84bb7db98308c6b11ce&type=Server",
    "https://www.roblox.com/share?code=c06c4e3ceb7bb644bfd8af298eb18d25&type=Server",
]
used_links = {}
REFRESH_TIME = 300  # 5 minutes

# Vouch tracking
vouch_messages = {}  # {vouch_msg_id: (user_id, ticket_channel_id)}

# ---------------- HELPERS ----------------
def admin_only():
    async def predicate(ctx):
        if ctx.author.guild_permissions.administrator:
            return True
        await ctx.send("❌ You don't have access to this command.")
        return False
    return commands.check(predicate)

async def get_ticket_creator(channel):
    for member, perms in channel.overwrites.items():
        if isinstance(member, discord.Member) and not member.bot:
            if perms.send_messages and perms.view_channel:
                return member
    match = re.search(r'\d{17,20}', channel.name)
    if match:
        return channel.guild.get_member(int(match.group()))
    return None

async def clean_used_links():
    while True:
        now = time.time()
        for link in list(used_links):
            if now - used_links[link] > REFRESH_TIME:
                del used_links[link]
        await asyncio.sleep(60)

# ---------------- EVENTS ----------------
@bot.event
async def on_ready():
    print(f'✅ Bot online as {bot.user} (ID: {bot.user.id})')
    bot.loop.create_task(clean_used_links())

@bot.event
async def on_member_join(member):
    order_channel = bot.get_channel(ORDER_CHANNEL_ID)
    vouch_channel = bot.get_channel(VOUCHES_CHANNEL_ID)
    event_channel = bot.get_channel(1407220478392926239)  # New event channel

    if order_channel:
        msg = await order_channel.send(f"🛍️ {member.mention} Buy Pets/Request Our Services Here! 🛍️")
        await asyncio.sleep(5)
        await msg.delete()

    if vouch_channel:
        msg = await vouch_channel.send(f"🎉 {member.mention} Check Out Our Reputable Vouches! 🎉")
        await asyncio.sleep(5)
        await msg.delete()

    if event_channel:
        msg = await event_channel.send(f"🎁 {member.mention} Check out our huge event giveaways! 🎁")
        await asyncio.sleep(5)
        await msg.delete()

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    # React to vouch messages
    if message.channel.id == VOUCHES_CHANNEL_ID:
        await message.add_reaction("❤️")

        # Check if user matches a vouch request
        for msg_id, (user_id, ticket_channel_id) in list(vouch_messages.items()):
            if message.author.id == user_id:
                try:
                    # Delete the vouch request message
                    vouch_msg = await message.channel.fetch_message(msg_id)
                    await vouch_msg.delete()
                    del vouch_messages[msg_id]
                except:
                    pass

    # Voting reactions
    if message.channel.id == 1401443587903852594:
        try:
            await message.add_reaction("<:w_:1401444970216427520>")
            await message.add_reaction("<:Le:1401444943356100731>")
        except Exception as e:
            print(f"❌ Failed to react: {e}")

    await bot.process_commands(message)

# ---------------- COMMANDS ----------------
@bot.command()
@admin_only()
async def gardenps(ctx):
    now = time.time()
    available_links = [link for link in PRIVATE_SERVER_LINKS if link not in used_links or now - used_links[link] > REFRESH_TIME]
    if not available_links:
        return await ctx.send("⏳ All private server links are in use. Try again later.")

    chosen = random.choice(available_links)
    used_links[chosen] = now

    embed = discord.Embed(
        title="✅ Join the Private Server",
        description=f"Click the link below or copy it manually:\n```{chosen}```\n🔗 [Join Server]({chosen})",
        color=0x2ecc71
    )
    await ctx.send(embed=embed)
    await ctx.send("📣 **Ping @seller after joining the server!**")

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
        return await ctx.send("❌ Prices channel not found.")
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
            "All payments must be Friends & Family.\n"
            "❌ Goods & Services payments will not be processed.\n"
            "➡️ After paying, ping your seller here."
        ),
        color=0xff0000
    )
    embed.add_field(name="PAYPAL", value="[Click Here](https://www.paypal.me/josephc2421)", inline=False)
    embed.add_field(name="CASHAPP", value="[Pay via CashApp](https://cash.app/$bloxlymarket)\n[Pay via Lemonade](https://cash.app/$bloxly)", inline=False)
    embed.add_field(name="STORE", value="[BloxlyMart Store](http://bloxly.shop/)", inline=False)
    await ctx.send(embed=embed)
    await ctx.send("📸 Send a screenshot with your username and email used for payment.")

@bot.command()
async def cmds(ctx):
    cmds_list = [
        "!gardenps - Get private server link (Admin)",
        "!pslist - View all private server links",
        "!prices - Fetch prices message",
        "!payment - Show payment instructions",
        "!cmds - List all commands",
        "!invite - Show invite instructions",
        "!done - Mark ticket as filled (Admin)"
    ]
    await ctx.send("**Available Commands:**\n" + "\n".join(cmds_list))

@bot.command()
async def invite(ctx):
    message = (
        "**📢 Earn More Invites & Rewards**\n\n"
        "1️⃣ Invite friends.\n"
        "2️⃣ Check rewards.\n"
        "3️⃣ Track progress with /invites.\n\n"
        "**🔥 Easy Invite Opportunities:**\n"
        "- <https://discord.gg/growgardenstock>\n"
        "- <https://discord.gg/growagardentrades>\n"
        "- <https://discord.gg/growagardenstore>\n"
        "- <https://discord.gg/rogarden>\n"
        "- <https://discord.gg/growagarden>\n"
        "- <https://discord.com/invite/petmart>\n"
    )
    await ctx.send(message)

@bot.command()
@admin_only()
async def done(ctx):
    """Ticket completion: fill order, thank user, vouch request."""
    if ctx.channel.category_id != TICKET_CATEGORY_ID:
        return await ctx.send("⚠️ Only in ticket channels.")

    creator = await get_ticket_creator(ctx.channel)
    if not creator:
        return await ctx.send("⚠️ Could not detect ticket creator.")

    role = ctx.guild.get_role(VERIFIED_ROLE_ID)
    vouch_channel = bot.get_channel(VOUCHES_CHANNEL_ID)

    if role:
        try:
            await creator.add_roles(role)
        except:
            await ctx.send("⚠️ Cannot assign role.")

    # Rename ticket to "filled"
    try:
        await ctx.channel.edit(name="filled")
    except:
        await ctx.send("⚠️ Cannot rename channel.")

    # Thank-you message
    await ctx.send(
        f"✅ Your order is filled, {creator.mention}! Thank you for purchasing.\n"
        f"📢 Remember to leave a vouch in {vouch_channel.mention}."
    )

    # Send vouch request
    vouch_msg = await vouch_channel.send(f"{creator.mention}, please leave a vouch! ✅")
    vouch_messages[vouch_msg.id] = (creator.id, ctx.channel.id)

    # Auto-delete vouch request after 30 minutes
    async def delete_vouch_later(msg_id):
        await asyncio.sleep(1800)
        if msg_id in vouch_messages:
            try:
                msg = await vouch_channel.fetch_message(msg_id)
                await msg.delete()
            except:
                pass
            del vouch_messages[msg_id]

    bot.loop.create_task(delete_vouch_later(vouch_msg.id))

# ---------------- START BOT ----------------
bot.run(TOKEN)
