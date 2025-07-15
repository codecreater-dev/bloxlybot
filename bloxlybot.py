import io
import os
import json
import discord
from discord.ext import commands, tasks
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
intents.guilds = True
bot = commands.Bot(command_prefix='!', intents=intents)

# ————— Persistence setup —————
POINTS_FILE  = "points.json"
TICKETS_FILE = "open_tickets.json"

if os.path.exists(POINTS_FILE):
    with open(POINTS_FILE, "r") as f:
        user_points = json.load(f)
else:
    user_points = {}

if os.path.exists(TICKETS_FILE):
    with open(TICKETS_FILE, "r") as f:
        open_tickets = json.load(f)
else:
    open_tickets = []

def save_points():
    with open(POINTS_FILE, "w") as f:
        json.dump(user_points, f)

def save_tickets():
    with open(TICKETS_FILE, "w") as f:
        json.dump(open_tickets, f)

# ————— Original config —————
PRIVATE_SERVER_LINKS = [
    "https://www.roblox.com/share?code=7cbd27e134dc14419dc6f59f0db4fae2&type=Server",
    "https://www.roblox.com/share?code=c06c4e3ceb7bb644bfd8af298eb18d25&type=Server",
    "https://www.roblox.com/share?code=1c22942037557d45a6437c8d9ce795ec&type=Server",
    "https://www.roblox.com/share?code=24d685f190d78d4a8fb56e16ae9c286f&type=Server",
    "https://www.roblox.com/share?code=64630bf5a8ac444bbf5cc45ef1a8141e&type=Server",
    "https://www.roblox.com/share?code=c78a76c177dad84bb7db98308c6b11ce&type=Server",
]
used_links   = {}
REFRESH_TIME = 300  # seconds

VOUCHES_CHANNEL_ID    = 1378129031202865162
ORDER_CHANNEL_ID      = 1378128360278065358
PRICES_CHANNEL_ID     = 1379768871191318548
PRICES_MESSAGE_ID     = 1394163381442969630

# ====== CLAIM POINTS CONFIG ======
CLAIM_OPTIONS = {
    1:  "744T sheckles",
    3:  "1x dragonfly / 200 Robux",
    5:  "1x of any pet / $5 / 1000 Robux",
    10: "3x of any pet / $15 / 2,500 Robux",
    15: "cb acc or giant pet / $20 / 3,000 Robux"
}

# ————— Ticket system config —————
STAFF_REWARDS_CHANNEL    = 1394342185637515385
STAFF_TICKETS_CATEGORY   = 1394578106127356036
TICKET_ARCHIVE_CHANNEL   = 1379258013285744640
SELLER_ROLE_ID           = 1383653061632983090
STAFF_ROLE_ID            = 1394346456546152528

# ————— Admin check helper —————
def admin_only():
    async def predicate(ctx):
        if ctx.author.guild_permissions.administrator:
            return True
        await ctx.send("❌ You don't have access to this command.")
        return False
    return commands.check(predicate)

# ————— Refresh ticket menu on startup —————
async def _refresh_ticket_embeds():
    ch = bot.get_channel(STAFF_REWARDS_CHANNEL)
    if not ch:
        print(f"⚠️ Staff-Rewards channel {STAFF_REWARDS_CHANNEL} not found.")
        return
    async for m in ch.history(limit=50):
        if m.author == bot.user and m.embeds:
            try: await m.delete()
            except: pass
    # Claim button
    await ch.send(embed=discord.Embed(
        title="🎯 Claim Points",
        description="Click to open a Claim ticket.",
        color=0x2ecc71
    ), view=ClaimButton())
    # Proof button
    await ch.send(embed=discord.Embed(
        title="📷 Proof of Points",
        description="Click to open a Proof ticket.",
        color=0x3498db
    ), view=ProofButton())
    # Stock button
    await ch.send(embed=discord.Embed(
        title="📦 Stock (Sellers Only)",
        description="Click to open a Stock ticket.",
        color=0x95a5a6
    ), view=StockButton())
    # Support button
    await ch.send(embed=discord.Embed(
        title="🛠️ Support / Ban Appeal",
        description="Click to open a Support ticket.",
        color=0xe74c3c
    ), view=SupportButton())

# ————— Background link-cleanup task —————
@tasks.loop(seconds=60)
async def clean_used_links():
    now = time.time()
    for link, ts in list(used_links.items()):
        if now - ts > REFRESH_TIME:
            del used_links[link]

# ————— Events —————
@bot.event
async def on_ready():
    print(f'✅ Bot is online as {bot.user} (ID: {bot.user.id})')

    # Register persistent views (buttons stay after restart)
    bot.add_view(ClaimButton())
    bot.add_view(ProofButton())
    bot.add_view(StockButton())
    bot.add_view(SupportButton())

    # Optional: clean server link timers
    bot.loop.create_task(clean_used_links())
    bot.loop.create_task(setup_ticket_buttons())

    # Send ticket buttons to the STAFF_REWARDS_CHANNEL

        await ticket_channel.send(
            embed=discord.Embed(
                title="🎯 Claim Points",
                description="Click below to claim rewards using your points.",
                color=0x2ecc71
            ),
            view=ClaimButton()
        )

        await ticket_channel.send(
            embed=discord.Embed(
                title="📷 Proof of Points",
                description="Provide proof of referrals or other point actions.",
                color=0x3498db
            ),
            view=ProofButton()
        )

        await ticket_channel.send(
            embed=discord.Embed(
                title="📦 Stock (Sellers Only)",
                description="Sellers can open a ticket to log stock changes.",
                color=0x95a5a6
            ),
            view=StockButton()
        )

        await ticket_channel.send(
            embed=discord.Embed(
                title="🛠️ Support",
                description="Use this to appeal a ban or request support.",
                color=0xe74c3c
            ),
            view=SupportButton()
        )

@bot.event
async def on_member_join(member):
    order_ch = bot.get_channel(ORDER_CHANNEL_ID)
    vouch_ch = bot.get_channel(VOUCHES_CHANNEL_ID)
    if order_ch:
        msg = await order_ch.send(f"🛍️ {member.mention} Buy Pets/Request Our Services Here!")
        await asyncio.sleep(5); await msg.delete()
    if vouch_ch:
        msg = await vouch_ch.send(f"🎉 {member.mention} Check Out Our Reputable Vouches!")
        await asyncio.sleep(5); await msg.delete()

@bot.event
async def on_message(message):
    if message.channel.id == VOUCHES_CHANNEL_ID and not message.author.bot:
        await message.add_reaction("❤️")
    if message.channel.name.endswith("-proof") and message.mentions:
        for m in message.mentions:
            try:
                await message.channel.set_permissions(m, view_channel=True, send_messages=True)
                await message.channel.send(f"{m.mention} added to the ticket.")
            except:
                await message.channel.send("❌ Could not add that user.")
    await bot.process_commands(message)

# ————— Utility commands —————
@bot.command()
@admin_only()
async def gardenps(ctx):
    now = time.time()
    avail = [l for l in PRIVATE_SERVER_LINKS if l not in used_links or now - used_links[l] > REFRESH_TIME]
    if not avail:
        return await ctx.send("⏳ All private server links are in use.")
    link = random.choice(avail); used_links[link] = now
    await ctx.send(embed=discord.Embed(
        title="✅ Join the Private Server",
        description=f"```{link}```\n🔗 [Join Server]({link})",
        color=0x2ecc71
    ))

@bot.command()
@admin_only()
async def pslist(ctx):
    now = time.time()
    lines = []
    for l in PRIVATE_SERVER_LINKS:
        if l in used_links:
            tl = max(0, REFRESH_TIME - (now - used_links[l]))
            lines.append(f"❌ {l} (Refresh in {int(tl)}s)")
        else:
            lines.append(f"✅ {l} (Available)")
    await ctx.send("\n".join(lines))

@bot.command()
async def prices(ctx):
    ch = bot.get_channel(PRICES_CHANNEL_ID)
    if not ch: return await ctx.send("❌ Could not find the prices channel.")
    try:
        msg = await ch.fetch_message(PRICES_MESSAGE_ID)
        await ctx.send(msg.content)
    except:
        await ctx.send("❌ Unable to fetch prices message.")

@bot.command()
async def payment(ctx):
    embed = discord.Embed(
        title="💳 PAYMENT INFORMATION",
        description=(
            "**📢 IMPORTANT NOTICE**\nAll payments **must** be sent as **'Friends & Family'**.\n"
            "❌ 'Goods & Services' payments will not be filled."
        ), color=0xff0000
    )
    embed.add_field(name="PayPal", value="[Click Here](https://www.paypal.me/josephc2421)", inline=False)
    embed.add_field(name="CashApp", value="[Click Here](https://cash.app/$bloxlymarket)", inline=False)
    embed.add_field(name="Store", value="[BloxlyMart Store](https://payhip.com/BloxlyMarket)", inline=False)
    await ctx.send(embed=embed)

@bot.command()
async def cmds(ctx):
    cmds = ["!gardenps (admin)", "!pslist (admin)", "!prices", "!payment", "!cmds",
            "!ticket", "!close", "!delete", "!points", "!points all", "!give", "!remove"]
    await ctx.send("**Commands:**\n" + "\n".join(cmds))

# ————— Ticket Views & Logic —————
class ClaimButton(discord.ui.View):
    @discord.ui.button(label="Open Claim Ticket", style=discord.ButtonStyle.green)
    async def open_claim(self, interaction: discord.Interaction, button: discord.ui.Button):
        chan = await create_ticket_channel(interaction, "claim")
        user_id = str(interaction.user.id)
        points = user_points.get(user_id, 0)

        # Show available rewards they can afford
        affordable = {cost: reward for cost, reward in CLAIM_OPTIONS.items() if cost <= points}
        if not affordable:
            await chan.send(f"{interaction.user.mention} you have **{points}** points.\n❌ You don’t have enough to claim any reward.")
            return

        await chan.send(f"{interaction.user.mention}, you have **{points}** points. Choose a reward to claim:")
        await chan.send(view=ClaimRewardDropdown(user_id, affordable))

class ClaimRewardDropdown(discord.ui.View):
    def __init__(self, user_id, options):
        super().__init__(timeout=None)
        self.user_id = user_id
        self.options = options

        dropdown = discord.ui.Select(
            placeholder="Select reward to claim",
            options=[
                discord.SelectOption(label=f"{cost}pt - {reward}", value=str(cost))
                for cost, reward in options.items()
            ]
        )
        dropdown.callback = self.claim_callback
        self.add_item(dropdown)

    async def claim_callback(self, interaction: discord.Interaction):
        if str(interaction.user.id) != self.user_id:
            return await interaction.response.send_message("❌ Only the ticket owner can claim.", ephemeral=True)

        selected_cost = int(interaction.data["values"][0])
        reward = self.options[selected_cost]
        current = user_points.get(self.user_id, 0)

        if current < selected_cost:
            return await interaction.response.send_message("❌ You no longer have enough points.", ephemeral=True)

        # Deduct, rename ticket, and confirm
        user_points[self.user_id] = current - selected_cost
        save_points()

        new_name = f"{reward.split()[0].lower()}-{interaction.user.name}".replace(" ", "-")
        try:
            await interaction.channel.edit(name=new_name[:100])  # Discord limit
        except:
            pass

        await interaction.response.send_message(
            f"✅ You claimed **{reward}** for **{selected_cost}** points.\n"
            f"🧾 You now have **{user_points[self.user_id]}** points remaining."
        )

class ProofModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Proof Points")
        self.add_item(discord.ui.InputText(
            label="Points to prove (1–99)", placeholder="Enter number", max_length=2))
    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer()
        chan = await create_ticket_channel(interaction, "proof")
        pts = int(self.children[0].value)
        await chan.edit(name=f"{pts}pt-{interaction.user.name}")
        await chan.send(f"{interaction.user.mention}, please upload proof images or tag a user to add.")
        view = ProofConfirmView(interaction.user.id, pts)
        await chan.send(f"<@{SELLER_ROLE_ID}> — confirm referrals for **{pts}** points:", view=view)

class ProofButton(discord.ui.View):
    @discord.ui.button(label="📷 Proof of Points", style=discord.ButtonStyle.blurple)
    async def open_proof(self, interaction, button):
        await interaction.response.send_modal(ProofModal())

class ProofConfirmView(discord.ui.View):
    def __init__(self, user_id: int, pts: int):
        super().__init__(timeout=None)
        self.user_id = user_id; self.pts = pts
    @discord.ui.button(label="✅ Confirm", style=discord.ButtonStyle.green)
    async def confirm(self, interaction, button):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("❌ Only admins.", ephemeral=True)
        user_points[str(self.user_id)] = user_points.get(str(self.user_id),0) + self.pts; save_points()
        await interaction.response.send_message(f"✅ Added **{self.pts}** points to <@{self.user_id}>.")
    @discord.ui.button(label="❌ Deny", style=discord.ButtonStyle.red)
    async def deny(self, interaction, button):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("❌ Only admins.", ephemeral=True)
        await interaction.response.send_message(f"❌ Denied. <@{self.user_id}> please redo proof or amount.")

class StockModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Pet Amount/Request")
        self.add_item(discord.ui.InputText(label="Pet Amount/Request", placeholder="Specify amount/type"))
    async def callback(self, interaction):
        await interaction.response.defer()
        chan = await create_ticket_channel(interaction, "stock")
        await chan.send(f"{interaction.user.mention} requests stock: {self.children[0].value}")

class StockButton(discord.ui.View):
    @discord.ui.button(label="📦 Stock (Sellers Only)", style=discord.ButtonStyle.gray)
    async def open_stock(self, interaction, button):
        if SELLER_ROLE_ID not in [r.id for r in interaction.user.roles]:
            return await interaction.response.send_message("❌ You lack the Seller role.", ephemeral=True)
        await interaction.response.send_modal(StockModal())

class SupportButton(discord.ui.View):
    @discord.ui.button(label="🛠️ Support / Ban Appeal", style=discord.ButtonStyle.red)
    async def open_support(self, interaction, button):
        await interaction.response.defer()
        chan = await create_ticket_channel(interaction, "support")
        await chan.send(f"{interaction.user.mention}, please explain your issue.")

async def create_ticket_channel(interaction: discord.Interaction, ticket_type: str):
    guild    = interaction.guild
    category = discord.utils.get(guild.categories, id=STAFF_TICKETS_CATEGORY)
    staff    = discord.utils.get(guild.roles, id=STAFF_ROLE_ID)
    if not category or not staff:
        return await interaction.response.send_message("❌ Ticket setup error.", ephemeral=True)
    ow = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        interaction.user:   discord.PermissionOverwrite(view_channel=True),
        staff:              discord.PermissionOverwrite(view_channel=True)
    }
    chan = await guild.create_text_channel(
        f"{interaction.user.name}-{ticket_type}", category=category, overwrites=ow)
    open_tickets.append({"id": chan.id, "type": ticket_type, "owner": interaction.user.id})
    save_tickets()
    await interaction.response.send_message(f"✅ {ticket_type.capitalize()} ticket created: {chan.mention}", ephemeral=True)
    return chan

# Close command with embed & buttons
class CloseTicketView(discord.ui.View):
    def __init__(self, chan):
        super().__init__(timeout=None)
        self.chan = chan
    @discord.ui.button(label="Archive", style=discord.ButtonStyle.green)
    async def archive(self, interaction, button):
        if interaction.channel != self.chan or not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("❌ Cannot archive.", ephemeral=True)
        guild = self.chan.guild
        await self.chan.set_permissions(guild.default_role, view_channel=False)
        for m in self.chan.members:
            if not m.guild_permissions.administrator:
                await self.chan.set_permissions(m, overwrite=None)
        await self.chan.edit(name="closed")
        tf = io.StringIO()
        async for msg in self.chan.history(limit=1000, oldest_first=True):
            ts = msg.created_at.strftime('%Y-%m-%d %H:%M:%S')
            auth = f"{msg.author.name}#{msg.author.discriminator}"
            tf.write(f"[{ts}] {auth}: {msg.content or '[Attachment]'}\n")
        tf.seek(0)
        file = discord.File(tf, filename=f"{self.chan.name}_transcript.txt")
        arc = bot.get_channel(TICKET_ARCHIVE_CHANNEL)
        if arc:
            await arc.send(f"📄 Transcript for `{self.chan.name}`", file=file)
        open_tickets[:] = [t for t in open_tickets if t["id"] != self.chan.id]
        save_tickets()
        await interaction.response.send_message("🔒 Ticket archived.", ephemeral=True)
    @discord.ui.button(label="Delete", style=discord.ButtonStyle.red)
    async def delete(self, interaction, button):
        if interaction.channel != self.chan or not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("❌ Cannot delete.", ephemeral=True)
        await interaction.response.send_message("🧹 Deleting in 3 seconds…", ephemeral=True)
        await asyncio.sleep(3)
        await self.chan.delete()

@bot.command()
async def close(ctx):
    if not isinstance(ctx.channel, discord.TextChannel):
        return await ctx.send("❌ Use this in a ticket channel.")
    embed = discord.Embed(title="Ticket Options", description="Choose an action:", color=0x3498db)
    await ctx.send(embed=embed, view=CloseTicketView(ctx.channel))

@bot.command()
@commands.has_permissions(administrator=True)
async def delete(ctx):
    await ctx.send("🧹 Deleting this ticket in 3 seconds…")
    await asyncio.sleep(3)
    await ctx.channel.delete()

@bot.group(invoke_without_command=True)
async def points(ctx, member: discord.Member = None):
    target = member or ctx.author
    pts = user_points.get(str(target.id), 0)
    await ctx.send(f"📊 **{target.mention}** has **{pts}** points.")

@points.command(name="all")
async def points_all(ctx):
    if not user_points:
        return await ctx.send("No points recorded yet.")
    lb = sorted(user_points.items(), key=lambda kv: kv[1], reverse=True)
    lines = []
    for uid, score in lb:
        m = ctx.guild.get_member(int(uid))
        name = m.display_name if m else f"<@{uid}>"
        lines.append(f"**{name}** — {score} points")
    await ctx.send("🏆 **Points Leaderboard:**\n" + "\n".join(lines))

@bot.command()
@commands.has_permissions(administrator=True)
async def give(ctx, amount: int, member: discord.Member):
    user_points[str(member.id)] = user_points.get(str(member.id), 0) + amount
    save_points()
    await ctx.send(f"✅ Gave **{amount}** points to {member.mention}.")

@bot.command()
@commands.has_permissions(administrator=True)
async def remove(ctx, amount: int, member: discord.Member):
    user_points[str(member.id)] = user_points.get(str(member.id), 0) - amount
    save_points()
    await ctx.send(f"✅ Removed **{amount}** points from {member.mention}.")

@bot.command()
async def ticket(ctx):
    try: await ctx.message.delete()
    except: pass
    await ctx.send("✅ Ticket menu is in the staff channel. Use those buttons to open tickets.")

async def setup_ticket_buttons():
    await bot.wait_until_ready()
    ticket_channel = bot.get_channel(STAFF_REWARDS_CHANNEL)
    if not ticket_channel:
        print("❌ Could not find the STAFF_REWARDS_CHANNEL.")
        return

    try:
        await ticket_channel.purge(limit=10)
    except Exception as e:
        print(f"❌ Failed to purge: {e}")

    await ticket_channel.send(
        embed=discord.Embed(
            title="🎯 Claim Points",
            description="Click below to claim rewards using your points.",
            color=0x2ecc71
        ),
        view=ClaimButton()
    )

    await ticket_channel.send(
        embed=discord.Embed(
            title="📷 Proof of Points",
            description="Provide proof of referrals or other point actions.",
            color=0x3498db
        ),
        view=ProofButton()
    )

    await ticket_channel.send(
        embed=discord.Embed(
            title="📦 Stock (Sellers Only)",
            description="Sellers can open a ticket to log stock changes.",
            color=0x95a5a6
        ),
        view=StockButton()
    )

    await ticket_channel.send(
        embed=discord.Embed(
            title="🛠️ Support",
            description="Use this to appeal a ban or request support.",
            color=0xe74c3c
        ),
        view=SupportButton()
    )

bot.run(TOKEN)
