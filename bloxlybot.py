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

guild_invites = {}
inviter_of = {}
left_users = {}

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

@bot.event
async def on_member_remove(member):
    inviter_id = inviter_of.get(member.id)
    inviter = member.guild.get_member(inviter_id)
    inviter_name = inviter.display_name if inviter else "Unknown"
    left_users[member.display_name] = inviter_name
    print(f'{member.display_name} left the server. Invited by: {inviter_name}')

@bot.command()
async def whoinvited(ctx, user_input: str = None):
    if user_input is None:
        member = ctx.author
    else:
        try:
            member_id = int(user_input)
            member = ctx.guild.get_member(member_id)
            if member is None:
                raise ValueError
        except ValueError:
            try:
                member = await commands.MemberConverter().convert(ctx, user_input)
            except commands.BadArgument:
                await ctx.send(f"❗ Could not find a user matching '{user_input}'.")
                return

    inviter_id = inviter_of.get(member.id)
    if inviter_id:
        inviter = ctx.guild.get_member(inviter_id)
        if inviter:
            await ctx.send(f'**{member.display_name}** was invited by **{inviter.display_name}** (ID: `{inviter.id}`).')
        else:
            await ctx.send(f'**{member.display_name}** was invited by someone who left the server (ID: `{inviter_id}`).')
    else:
        await ctx.send(f'❗ I have no invite record for **{member.display_name}**.')

@bot.command()
async def leavers(ctx):
    if not left_users:
        await ctx.send("✅ No one has left the server yet.")
        return

    message = "**🚪 People who left the server:**\n"
    for leaver, inviter in left_users.items():
        message += f"• {leaver} — invited by {inviter}\n"

    await ctx.send(message)

@bot.command(name='gardenps')
async def garden_ps(ctx):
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

@bot.command(name='pslist')
async def ps_list(ctx):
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

async def free_link_after_delay(link, delay_seconds):
    await asyncio.sleep(delay_seconds)
    if link in used_links:
        used_links.pop(link)
        print(f'♻️ Link freed for reuse: {link}')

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

    embed.add_field(
        name="\u200b",  # Empty line BEFORE Website Store
        value="\u200b",
        inline=False
    )

    embed.add_field(
        name="WEBSITE STORE",
        value="[BLOXLYMART STORE](https://payhip.com/BloxlyMarket)",
        inline=False
    )

    embed.add_field(
        name="\u200b",  # Empty line BEFORE CashApp
        value="\u200b",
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
        color=0x5cdb95  # Soft green tone
    )

    await ctx.send(embed=embed)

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

    # ✨ Send welcome message and delete it after 5 seconds
    welcome_channel = bot.get_channel(1378128360278065358)
    if welcome_channel:
        welcome_message = (
            f"✨ **Welcome, {member.mention}!** ✨\n"
            f"**Buy Pets / Request Our Services Here!** 🛒🌸"
        )
        msg = await welcome_channel.send(welcome_message)
        await asyncio.sleep(5)
        await msg.delete()

@bot.event
async def on_message(message):
    # Prevent the bot from reacting to its own messages
    if message.author == bot.user:
        return

    # Channel ID where reactions should occur
    TARGET_CHANNEL_ID = 1378129031202865162

    if message.channel.id == TARGET_CHANNEL_ID:
        try:
            await message.add_reaction("❤️")
        except discord.Forbidden:
            print("❗ Missing permission to add reactions.")
        except discord.HTTPException as e:
            print(f"❗ Failed to add reaction: {e}")

    # Allow commands to still work
    await bot.process_commands(message)
@bot.event
async def on_member_join(member):
    # Channel ID where the bot sends the vouch message
    WELCOME_CHANNEL_ID = 1378128360278065358

    channel = bot.get_channel(WELCOME_CHANNEL_ID)
    if channel:
        try:
            msg = await channel.send("✅ Check out our vouches")
            await asyncio.sleep(5)
            await msg.delete()
        except discord.Forbidden:
            print("❗ Missing permission to send or delete messages.")
        except discord.HTTPException as e:
            print(f"❗ Failed to send/delete welcome message: {e}")
JOIN_CHANNEL_ID = 1378128360278065358  # Channel to send welcome messages

@bot.event
async def on_member_join(member):
    channel = bot.get_channel(JOIN_CHANNEL_ID)
    if channel:
        message = await channel.send(f"Hey {member.mention}, **Buy Pets or Request Our Services Here!** 🌸")
        await asyncio.sleep(5)
        await message.delete()

@bot.command(name='testjoin')
async def test_join(ctx):
    channel = bot.get_channel(JOIN_CHANNEL_ID)
    if not channel:
        await ctx.send("❗ Could not find the join channel.")
        return

    message = await channel.send(f"Hey {ctx.author.mention}, **Buy Pets or Request Our Services Here!** 🌸 *(Test)*")
    await asyncio.sleep(5)
    await message.delete()
    await ctx.send("✅ Test join message sent and deleted.")

@bot.command(name='testvouchesping')
@commands.has_permissions(administrator=True)
async def test_vouches_ping(ctx):
    channel_id = 1378128360278065358  # Your channel ID
    channel = bot.get_channel(channel_id)
    if channel is None:
        await ctx.send("❗ Channel not found.")
        return

    # Replace with the role or user ID you want to ping
    ping_target = "<@&ROLE_ID_OR_USER_ID>"  # example: "<@&123456789012345678>" for a role

    message = f"{ping_target} Someone 'joined' (test)! Buy Pets/Request Our Services Here!"
    msg = await channel.send(message)
    await asyncio.sleep(5)
    await msg.delete()
    await ctx.send("Test join ping sent and deleted.")

@bot.command(name='cmds')
async def list_commands(ctx):
    embed = discord.Embed(
        title="Available Commands",
        description=(
            "**Main Commands:**\n"
            "• !gardenps — Get a private server link\n"
            "• !pslist — See currently used private server links\n"
            "• !prices — Show prices info\n"
            "• !payment — Payment instructions and links\n"
            "• !cbverify — Candy Blossom account verification instructions\n"
            "• !whoinvited [user] — See who invited a user\n"
            "• !leavers — List users who left and their inviters\n\n"
            "**Test Commands:**\n"
            "• !testgardenps — Test private server link command\n"
            "• !testpslist — Test private server list command\n"
            "• !testprices — Test prices command\n"
            "• !testpayment — Test payment instructions\n"
            "• !testcbverify — Test Candy Blossom verification instructions\n"
            "• !testwhoinvited — Test who invited command\n"
            "• !testleavers — Test leavers command\n"
            "• !testvouchesping — Test welcome ping for new joiners\n"
        ),
        color=0x3498db
    )
    await ctx.send(embed=embed)

bot.run(TOKEN)
