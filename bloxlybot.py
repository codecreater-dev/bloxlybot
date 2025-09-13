import os
import discord
from discord.ext import commands, tasks
import asyncio
import time
import random
import re

TOKEN = os.getenv("TOKEN")
if not TOKEN:
    print("❌ Bot token not found")
    exit(1)

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# ---------------- CONFIG ----------------
PRIVATE_SERVER_LINKS = [
    "https://www.roblox.com/share?code=7cbd27e134dc14419dc6f59f0db4fae2&type=Server",
    "https://www.roblox.com/share?code=1c22942037557d45a6437c8d9ce795ec&type=Server",
    "https://www.roblox.com/share?code=64630bf5a8ac444bbf5cc45ef1a8141e&type=Server",
]
used_links = {}
REFRESH_TIME = 300

VOUCHES_CHANNEL_ID = 1378129031202865162
ORDER_CHANNEL_ID = 1378128360278065358
PRICES_CHANNEL_ID = 1379768871191318548
PRICES_MESSAGE_ID = 1403862540647268363
TICKET_CATEGORY_ID = 1378491378518200394
VERIFIED_ROLE_ID = 1378477855532519504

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

@tasks.loop(seconds=60)
async def clean_used_links():
    now = time.time()
    for link in list(used_links):
        if now - used_links[link] > REFRESH_TIME:
            del used_links[link]

# ---------------- EVENTS ----------------
@bot.event
async def on_ready():
    print(f"✅ Bot online as {bot.user}")
    clean_used_links.start()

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

# ---------------- COMMANDS ----------------
@bot.command()
@admin_only()
async def gardenps(ctx):
    now = time.time()
    available = [link for link in PRIVATE_SERVER_LINKS if link not in used_links or now - used_links[link] > REFRESH_TIME]
    if not available:
        return await ctx.send("⏳ All private server links are in use. Try later.")
    chosen = random.choice(available)
    used_links[chosen] = now
    await ctx.send(f"✅ Join: {chosen}\n📣 Ping @seller when joined!")

@bot.command()
@admin_only()
async def pslist(ctx):
    now = time.time()
    lines = []
    for link in PRIVATE_SERVER_LINKS:
        if link in used_links:
            lines.append(f"❌ {link} (Refresh in {int(REFRESH_TIME - (now - used_links[link]))}s)")
        else:
            lines.append(f"✅ {link} (Available)")
    await ctx.send("\n".join(lines))

@bot.command()
@commands.has_permissions(administrator=True)
async def done(ctx):
    if ctx.channel.category_id != TICKET_CATEGORY_ID:
        return await ctx.send("⚠️ This command can only be used inside Ticket Tool tickets.")

    creator = await get_ticket_creator(ctx.channel)
    if not creator:
        return await ctx.send("⚠️ Could not detect ticket creator.")

    role = ctx.guild.get_role(VERIFIED_ROLE_ID)
    vouch_channel = bot.get_channel(VOUCHES_CHANNEL_ID)

    if role:
        try:
            await creator.add_roles(role)
        except discord.Forbidden:
            await ctx.send("⚠️ Cannot assign role.")

    try:
        await ctx.channel.edit(name="filled")
    except discord.Forbidden:
        await ctx.send("⚠️ Cannot rename ticket.")

    # Send transcript via Ticket Tool slash command
    for cmd in await bot.tree.fetch_commands(guild=ctx.guild):
        if cmd.name == "transcript":
            await cmd.callback(interaction=None, channel=ctx.channel)
            break

    # Send vouch request
    vouch_msg = await vouch_channel.send(f"{creator.mention}, please leave a vouch! ✅")
    vouch_messages[vouch_msg.id] = (creator.id, ctx.channel.id)

# ---------------- VOUCH DETECTION ----------------
@bot.event
async def on_message(message):
    if message.author.bot:
        return

    # Auto react in vouch channel
    if message.channel.id == VOUCHES_CHANNEL_ID:
        await message.add_reaction("❤️")
        for msg_id, (user_id, ticket_id) in list(vouch_messages.items()):
            if message.author.id == user_id:
                try:
                    vouch_msg = await message.channel.fetch_message(msg_id)
                    await vouch_msg.delete()
                    del vouch_messages[msg_id]

                    ticket_channel = message.guild.get_channel(ticket_id)
                    if ticket_channel:
                        # Run /close via slash command
                        for cmd in await bot.tree.fetch_commands(guild=message.guild):
                            if cmd.name == "close":
                                await cmd.callback(interaction=None, channel=ticket_channel)
                                break
                except:
                    pass

    await bot.process_commands(message)

# ---------------- START BOT ----------------
async def main():
    await bot.start(TOKEN)

import asyncio
asyncio.run(main())
