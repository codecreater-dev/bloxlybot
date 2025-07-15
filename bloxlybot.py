import io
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
    "https://www.roblox.com/share?code=7cbd27e134dc14419dc6f59f0db4fae2&type=Server",
    "https://www.roblox.com/share?code=c06c4e3ceb7bb644bfd8af298eb18d25&type=Server",
    "https://www.roblox.com/share?code=1c22942037557d45a6437c8d9ce795ec&type=Server",
    "https://www.roblox.com/share?code=24d685f190d78d4a8fb56e16ae9c286f&type=Server",
    "https://www.roblox.com/share?code=64630bf5a8ac444bbf5cc45ef1a8141e&type=Server",
    "https://www.roblox.com/share?code=c78a76c177dad84bb7db98308c6b11ce&type=Server",
]

used_links = {}
REFRESH_TIME = 300  # 5 minutes

VOUCHES_CHANNEL_ID = 1378129031202865162
ORDER_CHANNEL_ID   = 1378128360278065358
PRICES_CHANNEL_ID  = 1379768871191318548
PRICES_MESSAGE_ID  = 1394163381442969630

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

def admin_only():
    async def predicate(ctx):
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
    available_links = [
        link for link in PRIVATE_SERVER_LINKS
        if link not in used_links or now - used_links[link] > REFRESH_TIME
    ]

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
            "➡️ **ONLY PUT YOUR TOTAL AMOUNT**\n\n"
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
        "!prices - Fetch prices message",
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


# ====== TICKET SYSTEM CODE ======

STAFF_REWARDS_CHANNEL  = 1386706251030855740
STAFF_TICKETS_CATEGORY = 1394578106127356036
SELLER_ROLE_ID         = 1383653061632983090
STAFF_ROLE_ID          = 1394346456546152528
user_points = {}

class ClaimButton(discord.ui.View):
    @discord.ui.button(label="Open Claim Ticket", style=discord.ButtonStyle.green)
    async def open_claim(self, interaction, button):
        await create_ticket_channel(interaction, "claim")

class ProofButton(discord.ui.View):
    @discord.ui.button(label="Open Proof Ticket", style=discord.ButtonStyle.blurple)
    async def open_proof(self, interaction, button):
        await create_ticket_channel(interaction, "proof")

class StockButton(discord.ui.View):
    @discord.ui.button(label="Open Stock Ticket", style=discord.ButtonStyle.gray)
    async def open_stock(self, interaction, button):
        if SELLER_ROLE_ID not in [r.id for r in interaction.user.roles]:
            return await interaction.response.send_message("❌ Only sellers can open stock tickets.", ephemeral=True)
        await create_ticket_channel(interaction, "stock")

class SupportButton(discord.ui.View):
    @discord.ui.button(label="Open Support Ticket", style=discord.ButtonStyle.red)
    async def open_support(self, interaction, button):
        await create_ticket_channel(interaction, "support")

async def create_ticket_channel(interaction: discord.Interaction, ticket_type: str):
    guild    = interaction.guild
    category = discord.utils.get(guild.categories, id=STAFF_TICKETS_CATEGORY)
    if not category:
        return await interaction.response.send_message("❌ Ticket category not found.", ephemeral=True)

    staff_role = discord.utils.get(guild.roles, id=STAFF_ROLE_ID)
    if not staff_role:
        return await interaction.response.send_message("❌ Staff role not found.", ephemeral=True)

    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        interaction.user:     discord.PermissionOverwrite(view_channel=True),
        staff_role:           discord.PermissionOverwrite(view_channel=True)
    }

    if ticket_type == "stock":
        seller = discord.utils.get(guild.roles, id=SELLER_ROLE_ID)
        if not seller:
            return await interaction.response.send_message("❌ Seller role not found.", ephemeral=True)
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user:     discord.PermissionOverwrite(view_channel=True),
            seller:               discord.PermissionOverwrite(view_channel=True)
        }

    channel = await guild.create_text_channel(
        name=f"{interaction.user.name.lower()}-{ticket_type}",
        category=category,
        overwrites=overwrites
    )
    await interaction.response.send_message(f"✅ Ticket created: {channel.mention}", ephemeral=True)

    if ticket_type == "proof":
        await channel.send(f"**{interaction.user.mention}**, send proof or refer a customer.")
        await channel.send("Select points:", view=PointDropdown(interaction.user.id))

class PointDropdown(discord.ui.View):
    def __init__(self, user_id):
        super().__init__(timeout=None)
        self.user_id = user_id
        self.add_item(discord.ui.Select(
            placeholder="Select points (1–10)",
            options=[discord.SelectOption(label=str(i), value=str(i)) for i in range(1, 11)],
            custom_id="point_select"
        ))

    @discord.ui.select(custom_id="point_select")
    async def select_callback(self, interaction, select):
        if interaction.user.id != self.user_id:
            return(await interaction.response.send_message("❌ Only the ticket creator can select points.", ephemeral=True))
        value = int(select.values[0])
        await interaction.response.send_message(f"⏳ You selected **{value}** points. Waiting for admin...", view=PointConfirmButtons(self.user_id, value))

class PointConfirmButtons(discord.ui.View):
    def __init__(self, user_id, value):
        super().__init__(timeout=None)
        self.user_id = user_id
        self.value   = value

    @discord.ui.button(label="✅ Confirm", style=discord.ButtonStyle.green)
    async def confirm(self, interaction, button):
        if not interaction.user.guild_permissions.administrator:
            return(await interaction.response.send_message("❌ Only admins can confirm.", ephemeral=True))
        user_points[self.user_id] = user_points.get(self.user_id, 0) + self.value
        await interaction.response.send_message(f"✅ {self.value} points confirmed for <@{self.user_id}>. Total: **{user_points[self.user_id]}**.")

    @discord.ui.button(label="❌ Deny", style=discord.ButtonStyle.red)
    async def deny(self, interaction, button):
        if not interaction.user.guild_permissions.administrator:
            return(await interaction.response.send_message("❌ Only admins can deny.", ephemeral=True))
        await interaction.response.send_message("❌ Request denied.")

@bot.command()
async def ticket(ctx):
    try:
        await ctx.message.delete()
    except discord.Forbidden:
        pass
    await ctx.send("✅ Ticket menu has been posted to staff channel. Use the buttons there to open tickets.")

@bot.command()
async def close(ctx):
    if not isinstance(ctx.channel, discord.TextChannel):
        return await ctx.send("❌ This command can only be used in ticket channels.")
    guild = ctx.guild
    await ctx.channel.set_permissions(guild.default_role, view_channel=False)
    for target in ctx.channel.overwrites:
        if isinstance(target, discord.Member) and not target.guild_permissions.administrator:
            await ctx.channel.set_permissions(target, overwrite=None)
    await ctx.channel.edit(name="closed")
    transcript = io.StringIO()
    async for msg in ctx.channel.history(limit=1000, oldest_first=True):
        ts = msg.created_at.strftime('%Y-%m-%d %H:%M:%S')
        author = f"{msg.author.name}#{msg.author.discriminator}"
        content = msg.content or "[Embed/Attachment]"
        transcript.write(f"[{ts}] {author}: {content}\n")
    transcript.seek(0)
    file = discord.File(transcript, filename=f"{ctx.channel.name}_transcript.txt")
    archive = bot.get_channel(STAFF_REWARDS_CHANNEL)
    if archive:
        await archive.send(f"📄 Transcript for `{ctx.channel.name}`", file=file)
    await ctx.send(f"🔒 Ticket closed by {ctx.author.mention}. Transcript archived.")

@bot.command()
@commands.has_permissions(administrator=True)
async def delete(ctx):
    if not isinstance(ctx.channel, discord.TextChannel):
        return await ctx.send("❌ This command must be used inside a ticket channel.")
    await ctx.send("🧹 Deleting this ticket in 3 seconds...")
    await asyncio.sleep(3)
    await ctx.channel.delete()

@bot.command()
async def points(ctx, member: discord.Member=None):
    target = member or ctx.author
    total = user_points.get(target.id, 0)
    await ctx.send(f"📊 **{target.mention}** has **{total}** points.")

@bot.command()
@commands.has_permissions(administrator=True)
async def add(ctx, member: discord.Member, amount: int):
    if amount <= 0:
        return await ctx.send("❌ Please provide a positive number of points to add.")
    user_points[member.id] = user_points.get(member.id, 0) + amount
    await ctx.send(f"✅ Added **{amount}** points to {member.mention}. Total: **{user_points[member.id]}**.")

bot.run(TOKEN)
