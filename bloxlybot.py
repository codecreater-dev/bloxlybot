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
vouch_messages = {}  # {vouch_channel_message_id: (ticket_creator_id, ticket_channel_id)}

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

async def impersonate_command(channel, user, command: str):
    """Send a command via webhook as the ticket creator"""
    webhook = await channel.create_webhook(name=user.name)
    try:
        await webhook.send(
            command,
            username=user.name,
            avatar_url=user.display_avatar.url
        )
    finally:
        await webhook.delete()

# ----------------------------
# Events
# ----------------------------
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
    if message.author.bot:
        return

    # ❤️ Auto-add reaction in vouches channel
    if message.channel.id == VOUCHES_CHANNEL_ID:
        await message.add_reaction("❤️")

        # Check if this user is linked to a vouch request
        for msg_id, (user_id, ticket_channel_id) in list(vouch_messages.items()):
            if message.author.id == user_id:
                try:
                    # Delete the vouch request message after 30 minutes
                    asyncio.create_task(delete_vouch_after_delay(msg_id, message.channel, 1800))
                    
                    # Send $close via webhook in ticket channel
                    ticket_channel = message.guild.get_channel(ticket_channel_id)
                    if ticket_channel:
                        await impersonate_command(ticket_channel, message.author, "$close")

                    del vouch_messages[msg_id]
                except:
                    pass

    await bot.process_commands(message)

async def delete_vouch_after_delay(msg_id, channel, delay):
    await asyncio.sleep(delay)
    try:
        msg = await channel.fetch_message(msg_id)
        await msg.delete()
    except:
        pass

# ----------------------------
# Commands
# ----------------------------
@bot.command()
@admin_only()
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

    # Rename ticket to "filled"
    try:
        await ctx.channel.edit(name="filled")
    except discord.Forbidden:
        await ctx.send("⚠️ Cannot rename this ticket channel.")

    # Send order completion + $transcript in ticket
    await ctx.send(
        f"✅ Your order is filled, {creator.mention}! Thank you for purchasing.\n"
        f"📢 Remember to leave a vouch in {vouches_channel.mention}."
    )
    await impersonate_command(ctx.channel, creator, "$transcript")

    # Send vouch request in vouches channel
    vouch_msg = await vouches_channel.send(
        f"{creator.mention}, please leave a vouch! ✅"
    )
    vouch_messages[vouch_msg.id] = (creator.id, ctx.channel.id)

# ----------------------------
# Start bot
# ----------------------------
if __name__ == "__main__":
    asyncio.run(bot.start(TOKEN))
