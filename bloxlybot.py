import os
import discord
import asyncio
from discord.ext import commands
import io

TOKEN = os.getenv("TOKEN")

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# Replace these with your actual channel IDs
ARCHIVE_CHANNEL_ID = 1386706251030855740
VOUCHES_CHANNEL_ID = 1378129031202865162
ORDER_CHANNEL_ID = 1378128360278065358
PRICES_CHANNEL_ID = 1379768871191318548
PRICES_MESSAGE_ID = 1383300514485108787

# ----- On Ready -----
@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user} (ID: {bot.user.id})")


# ----- Utility Commands -----

@bot.command()
async def prices(ctx):
    """Fetches the prices message."""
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
    """Sends payment instructions."""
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
        value=(
            "⚠️ **DO NOT PUT ANYTHING IN THE PAYMENT NOTE!**\n\n"
            "**Paypal:** **[Click Here](https://www.paypal.me/josephc2421)**\n"
        
        ),
        inline=False
    )

    embed.add_field(
        name="__**━━ <:cashapp:1388957465474764950> CASHAPP ━━**__",
        value=(
            "⚠️ **WHEN PAYING:**\n"
            "➡️ **DO NOT PUT ANYTHING IN THE NOTE**\n"
            "➡️ **ONLY PUT YOUR TOTAL AMOUNT OR A PERIOD**\n\n"
            "**[CLICK HERE TO PAY VIA CASHAPP](https://cash.app/$bloxlymarket)**\n\u200b"
        ),
        inline=False
    )

    embed.add_field(
        name="__**━━ 🛒 WEBSITE STORE ━━**__",
        value=(
            "⚠️ **ONLY USE THE WEBSITE IF YOU DON'T HAVE OTHER PAYMENT OPTIONS**\n\n"
            "**[BloxlyMart Store](https://payhip.com/BloxlyMarket)**\n\u200b"
        ),
        inline=False
    )

    await ctx.send(embed=embed)


@bot.command()
async def cmds(ctx):
    cmds_list = [
        "!prices - Fetch price list",
        "!payment - Payment info",
        "!cmds - This command"
    ]
    await ctx.send("**Available Commands:**\n" + "\n".join(cmds_list))


@bot.command()
@commands.has_permissions(administrator=True)
async def add(ctx, member: discord.Member):
    """Adds a user to the current channel (used in tickets)."""
    await ctx.channel.set_permissions(member, view_channel=True, send_messages=True)
    await ctx.send(f"✅ {member.mention} was added to this channel.")


@bot.command(name="vouch")
async def vouch(ctx):
    """Auto-reacts in the vouches channel (if used)."""
    if ctx.channel.id == VOUCHES_CHANNEL_ID:
        await ctx.message.add_reaction("❤️")


@bot.event
async def on_message(message):
    if message.channel.id == VOUCHES_CHANNEL_ID and not message.author.bot:
        await message.add_reaction("❤️")
    await bot.process_commands(message)


bot.run(TOKEN)
