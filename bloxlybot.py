import os
import discord
from discord.ext import commands
import random
import asyncio
import time
import re

# ----------------------------
# Discord Bot Setup
# ----------------------------
TOKEN = os.getenv("TOKEN")
if not TOKEN:
    print("❌ ERROR: Bot token not found in environment variables.")
    exit(1)

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

# ----------------------------
# Config
# ----------------------------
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

VOUCHES_CHANNEL_ID = 1378129031202865162
ORDER_CHANNEL_ID = 1378128360278065358
PRICES_CHANNEL_ID = 1379768871191318548
PRICES_MESSAGE_ID = 1403862540647268363
TICKET_CATEGORY_ID = 1378491378518200394
VERIFIED_ROLE_ID = 1378477855532519504

# Store vouch messages for ticket system
vouch_messages = {}  # {vouch_channel_message_id: ticket_creator_id}

# ----------------------------
# Helper Functions
# ----------------------------
def admin_only():
    async def predicate(ctx):
        if ctx.author.guild_permissions.administrator:
            return True
        await ctx.send("❌ You don't have access to this command.")
        return False
    return commands.check(predicate)

async def get_ticket_creator(channel):
    # Check permission overwrites for the ticket creator
    for member, perms in channel.overwrites.items():
        if isinstance(member, discord.Member) and not member.bot:
            if perms.send_messages and perms.view_channel:
                return member
    # Fallback: parse user ID from channel name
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

# ----------------------------
# Events
# ----------------------------
@bot.event
async def on_ready():
    print(f'✅ Bot is online as {bot.user} (ID: {bot.user.id})')
    bot.loop.create_task(clean_used_links())

@bot.event
async def on_member_join(member):
    # Welcome messages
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
   @bot.event
async def on_message(message):
    if message.author.bot:
        return

    # ❤️ Auto-add reaction in vouches channel
    if message.channel.id == VOUCHES_CHANNEL_ID:
        await message.add_reaction("❤️")

        # Check if this user is the one linked to a vouch request
        for msg_id, user_id in list(vouch_messages.items()):
            if message.author.id == user_id:
                try:
                    # Delete the vouch request message
                    vouch_msg = await message.channel.fetch_message(msg_id)
                    await vouch_msg.delete()
                    del vouch_messages[msg_id]

                    # Find the ticket channel where this user was the creator
                    for channel in message.guild.channels:
                        if channel.category_id == TICKET_CATEGORY_ID:
                            creator = await get_ticket_creator(channel)
                            if creator and creator.id == user_id:
                                # Send transcript & close commands
                                await channel.send("$transcript")
                                await channel.send("$close")
                                break
                except:
                    pass

    # 🎯 W/L Voting reactions
    if message.channel.id == 1401443587903852594:
        try:
            await message.add_reaction("<:w_:1401444970216427520>")
            await message.add_reaction("<:Le:1401444943356100731>")
        except Exception as e:
            print(f"❌ Failed to react in voting channel: {e}")

    # ✅ Always process bot commands last
    await bot.process_commands(message)

# ----------------------------
# Commands
# ----------------------------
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
        color=0x2ecc71
    )
    await ctx.send(embed=embed)
    await ctx.send("📣 **Ping @seller when you have joined the private server!**")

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
        name="__**━━ PAYPAL ━━**__",
        value="⚠️ **DO NOT PUT ANYTHING IN THE PAYMENT NOTE!**\n\n**Paypal:** [Click Here](https://www.paypal.me/josephc2421)",
        inline=False
    )

    embed.add_field(
        name="__**━━ CASHAPP ━━**__",
        value="⚠️ **PUT A PERIOD IN THE NOTE ONLY!**\n\n[Pay via CashApp](https://cash.app/$bloxlymarket)\n[Pay via Lemonade](https://cash.app/$bloxly)",
        inline=False
    )

    embed.add_field(
        name="__**━━ WEBSITE STORE ━━**__",
        value="⚠️ **ONLY USE THE WEBSITE IF YOU DON'T HAVE OTHER PAYMENT OPTIONS**\n\n[BloxlyMart Store](http://bloxly.shop/)",
        inline=False
    )

    await ctx.send(embed=embed)
    await ctx.send("📸 **Send a screenshot with your username and email used for the payment.**")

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

@bot.command()
async def invite(ctx):
    message = (
        "**📢 How to Earn More Invites & Rewards!**\n\n"
        "1️⃣ Invite your friends to join our server.\n"
        "2️⃣ Check rewards in <#1394342185637515385>.\n"
        "3️⃣ Use `/invites` in <#1379261522303254568> to track your progress.\n\n"
        "⚠️ Reminder: Your invites only count if your friends join AND stay in the server!\n\n"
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
@commands.has_permissions(administrator=True)
async def done(ctx):
    if ctx.channel.category_id != TICKET_CATEGORY_ID:
        await ctx.send("⚠️ This command can only be used inside Ticket Tool tickets.")
        return

    creator = await get_ticket_creator(ctx.channel)
    if not creator:
        await ctx.send("⚠️ Could not detect the ticket creator.")
        return

    role = ctx.guild.get_role(VERIFIED_ROLE_ID)
    vouches_channel = ctx.guild.get_channel(VOUCHES_CHANNEL_ID)

    # Assign verified role
    if creator and role:
        try:
            await creator.add_roles(role)
        except discord.Forbidden:
            await ctx.send(f"⚠️ Cannot assign role to {creator.mention}.")

    # Rename the ticket channel to "filled"
    try:
        await ctx.channel.edit(name="filled")
    except discord.Forbidden:
        await ctx.send("⚠️ Cannot rename this ticket channel.")

    # Send order completion + transcript in the ticket
    await ctx.send(
        f"✅ Your order is filled, {creator.mention}! Thank you for purchasing.\n"
        f"📢 Remember to leave a vouch in {vouches_channel.mention}."
    )
    await ctx.send("$transcript")

    # Send vouch request in the vouches channel
    vouch_msg = await vouches_channel.send(
        f"{creator.mention}, please leave a vouch! ✅"
    )
    vouch_messages[vouch_msg.id] = (creator.id, ctx.channel.id)  # store user + ticket channel


@bot.event
async def on_message(message):
    if message.author.bot:
        return

    # ❤️ Auto-add reaction in vouches channel
    if message.channel.id == VOUCHES_CHANNEL_ID:
        await message.add_reaction("❤️")

        # Check if this user is linked to a vouch request
        for msg_id, (user_id, ticket_channel_id) in list(vouch_messages.items()):
            if message.author.id == user_id:
                try:
                    # Delete the vouch request message
                    vouch_msg = await message.channel.fetch_message(msg_id)
                    await vouch_msg.delete()
                    del vouch_messages[msg_id]

                    # Send $close in the user's ticket channel
                    ticket_channel = message.guild.get_channel(ticket_channel_id)
                    if ticket_channel:
                        await ticket_channel.send("$close")
                except:
                    pass

    # 🎯 W/L Voting reactions
    if message.channel.id == 1401443587903852594:
        try:
            await message.add_reaction("<:w_:1401444970216427520>")
            await message.add_reaction("<:Le:1401444943356100731>")
        except Exception as e:
            print(f"❌ Failed to react in voting channel: {e}")

    # ✅ Always process bot commands last
    await bot.process_commands(message)

# ----------------------------
# Start bot
# ----------------------------
if __name__ == "__main__":
    asyncio.run(bot.start(TOKEN))
