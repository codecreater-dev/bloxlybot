import io
import os
import json
import discord
from discord.ext import commands, tasks
import random
import asyncio
import time

# ————— Persistence files —————
POINTS_FILE  = "points.json"
TICKETS_FILE = "open_tickets.json"

# ————— Load or initialize —————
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

# ————— Bot setup —————
TOKEN = os.getenv("TOKEN")
if not TOKEN:
    print("❌ Bot token not found.")
    exit(1)

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# ————— Config —————
PRIVATE_SERVER_LINKS = [
    "https://www.roblox.com/share?code=7cbd27e134dc14419dc6f59f0db4fae2&type=Server",
    "https://www.roblox.com/share?code=c06c4e3ceb7bb644bfd8af298eb18d25&type=Server",
    "https://www.roblox.com/share?code=1c22942037557d45a6437c8d9ce795ec&type=Server",
    "https://www.roblox.com/share?code=24d685f190d78d4a8fb56e16ae9c286f&type=Server",
    "https://www.roblox.com/share?code=64630bf5a8ac444bbf5cc45ef1a8141e&type=Server",
    "https://www.roblox.com/share?code=c78a76c177dad84bb7db98308c6b11ce&type=Server",
]
used_links       = {}
REFRESH_TIME     = 300  # seconds

VOUCHES_CHANNEL_ID     = 1378129031202865162
ORDER_CHANNEL_ID       = 1378128360278065358
PRICES_CHANNEL_ID      = 1379768871191318548
PRICES_MESSAGE_ID      = 1394163381442969630

STAFF_REWARDS_CHANNEL  = 1386706251030855740
STAFF_TICKETS_CATEGORY = 1394578106127356036
SELLER_ROLE_ID         = 1383653061632983090
STAFF_ROLE_ID          = 1394346456546152528

# ————— Helpers & Auth —————
def admin_only():
    async def pred(ctx):
        if ctx.author.guild_permissions.administrator:
            return True
        await ctx.send("❌ You don't have access to this command.")
        return False
    return commands.check(pred)

# ————— Startup: clear old embeds & post fresh ticket menu —————
async def _refresh_ticket_embeds():
    channel = bot.get_channel(STAFF_REWARDS_CHANNEL)
    if not channel:
        print(f"⚠️ Staff channel {STAFF_REWARDS_CHANNEL} not found.")
        return
    async for msg in channel.history(limit=100):
        if msg.author == bot.user and msg.embeds:
            try:
                await msg.delete()
            except discord.Forbidden:
                pass

    # post ticket embeds
    await channel.send(
        embed=discord.Embed(
            title="🎯 Claim Points",
            description="Click to open a Claim ticket.",
            color=0x2ecc71
        ),
        view=ClaimButton()
    )
    await channel.send(
        embed=discord.Embed(
            title="📷 Proof of Points",
            description="Click to open a Proof ticket.",
            color=0x3498db
        ),
        view=ProofButton()
    )
    await channel.send(
        embed=discord.Embed(
            title="📦 Stock (Sellers Only)",
            description="Click to open a Stock ticket.",
            color=0x95a5a6
        ),
        view=StockButton()
    )
    await channel.send(
        embed=discord.Embed(
            title="🛠️ Support / Ban Appeal",
            description="Click to open a Support ticket.",
            color=0xe74c3c
        ),
        view=SupportButton()
    )

# ————— Background task: clean used links —————
@tasks.loop(seconds=60)
async def clean_used_links():
    now = time.time()
    for link in list(used_links):
        if now - used_links[link] > REFRESH_TIME:
            del used_links[link]

# ————— Bot events —————
@bot.event
async def on_ready():
    await bot.wait_until_ready()
    print(f"✅ Bot online as {bot.user}")
    clean_used_links.start()
    await _refresh_ticket_embeds()

@bot.event
async def on_member_join(member):
    order_ch = bot.get_channel(ORDER_CHANNEL_ID)
    vouch_ch = bot.get_channel(VOUCHES_CHANNEL_ID)
    if order_ch:
        msg = await order_ch.send(f"🛍️ {member.mention} Buy Pets/Request Here!")
        await asyncio.sleep(5)
        await msg.delete()
    if vouch_ch:
        msg = await vouch_ch.send(f"🎉 {member.mention} Check Out Our Vouches!")
        await asyncio.sleep(5)
        await msg.delete()

@bot.event
async def on_message(message):
    if message.channel.id == VOUCHES_CHANNEL_ID and not message.author.bot:
        await message.add_reaction("❤️")
    await bot.process_commands(message)

# ————— Ticket Views —————
class ClaimButton(discord.ui.View):
    @discord.ui.button(label="Open Claim Ticket", style=discord.ButtonStyle.green)
    async def open(self, inter, btn):
        await create_ticket_channel(inter, "claim")

class ProofButton(discord.ui.View):
    @discord.ui.button(label="Open Proof Ticket", style=discord.ButtonStyle.blurple)
    async def open(self, inter, btn):
        await create_ticket_channel(inter, "proof")

class StockModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Stock Request")
        self.add_item(discord.ui.InputText(
            label="Pet Amount/Request",
            placeholder="Specify amount of pets or type"
        ))
    async def callback(self, inter):
        chan = await create_ticket_channel(inter, "stock")
        await chan.send(f"{inter.user.mention} requested: {self.children[0].value}")

class StockButton(discord.ui.View):
    @discord.ui.button(label="Open Stock Ticket", style=discord.ButtonStyle.gray)
    async def open(self, inter, btn):
        if SELLER_ROLE_ID not in [r.id for r in inter.user.roles]:
            return await inter.response.send_message("❌ You do not have the required role.", ephemeral=True)
        await inter.response.send_modal(StockModal())

class SupportButton(discord.ui.View):
    @discord.ui.button(label="Open Support Ticket", style=discord.ButtonStyle.red)
    async def open(self, inter, btn):
        await create_ticket_channel(inter, "support")

# ————— Ticket creation helper —————
async def create_ticket_channel(inter: discord.Interaction, ttype: str):
    guild = inter.guild
    cat   = discord.utils.get(guild.categories, id=STAFF_TICKETS_CATEGORY)
    staff = discord.utils.get(guild.roles,      id=STAFF_ROLE_ID)
    if not cat or not staff:
        return await inter.response.send_message("❌ Ticket setup error.", ephemeral=True)

    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        inter.user:         discord.PermissionOverwrite(view_channel=True),
        staff:              discord.PermissionOverwrite(view_channel=True)
    }
    chan = await guild.create_text_channel(f"{inter.user.name}-{ttype}", category=cat, overwrites=overwrites)
    open_tickets.append({"id": chan.id, "type": ttype, "owner": inter.user.id})
    save_tickets()
    await inter.response.send_message(f"✅ {ttype.capitalize()} ticket created: {chan.mention}", ephemeral=True)
    return chan

# ————— Proof ticket dropdown & confirm —————
class PointDropdown(discord.ui.View):
    def __init__(self, uid):
        super().__init__(timeout=None)
        self.uid = uid
        self.add_item(discord.ui.Select(
            placeholder="Select points (1–10)",
            options=[discord.SelectOption(label=str(i), value=str(i)) for i in range(1,11)],
            custom_id="pts"
        ))
    @discord.ui.select(custom_id="pts")
    async def select(self, inter, select):
        if inter.user.id != self.uid:
            return await inter.response.send_message("❌ Only creator can select.", ephemeral=True)
        v = int(select.values[0])
        await inter.response.send_message(f"⏳ {v} points selected. Waiting for admin…", view=PointConfirm(self.uid, v))

class PointConfirm(discord.ui.View):
    def __init__(self, uid, v):
        super().__init__(timeout=None)
        self.uid = uid; self.v = v
    @discord.ui.button("✅ Confirm", style=discord.ButtonStyle.green)
    async def yes(self, inter, btn):
        if not inter.user.guild_permissions.administrator:
            return await inter.response.send_message("❌ Only admins.", ephemeral=True)
        user_points[str(self.uid)] = user_points.get(str(self.uid),0) + self.v
        save_points()
        await inter.response.send_message(f"✅ {self.v} pts confirmed for <@{self.uid}>. Total: **{user_points[str(self.uid)]}**")
    @discord.ui.button("❌ Deny", style=discord.ButtonStyle.red)
    async def no(self, inter, btn):
        if not inter.user.guild_permissions.administrator:
            return await inter.response.send_message("❌ Only admins.", ephemeral=True)
        await inter.response.send_message("❌ Request denied.")

# ————— Commands —————
@bot.command()
@admin_only()
async def gardenps(ctx):
    now = time.time()
    avail = [l for l in PRIVATE_SERVER_LINKS if l not in used_links or now-used_links[l]>REFRESH_TIME]
    if not avail:
        return await ctx.send("⏳ All private servers in use.")
    link = random.choice(avail)
    used_links[link] = now
    await ctx.send(embed=discord.Embed(
        title="✅ Join Private Server",
        description=f"```{link}```\n🔗 [Join]({link})",
        color=0x2ecc71
    ))

@bot.command()
@admin_only()
async def pslist(ctx):
    now = time.time()
    lines = []
    for l in PRIVATE_SERVER_LINKS:
        if l in used_links:
            tl = max(0, REFRESH_TIME-(now-used_links[l]))
            lines.append(f"❌ {l} (Refresh in {int(tl)}s)")
        else:
            lines.append(f"✅ {l} (Available)")
    await ctx.send("\n".join(lines))

@bot.command()
async def prices(ctx):
    ch = bot.get_channel(PRICES_CHANNEL_ID)
    if not ch: return await ctx.send("❌ Prices channel not found.")
    try:
        msg = await ch.fetch_message(PRICES_MESSAGE_ID)
        await ctx.send(msg.content)
    except:
        await ctx.send("❌ Unable to fetch prices.")

@bot.command()
async def payment(ctx):
    await ctx.send(embed=discord.Embed(
        title="💳 PAYMENT INFO",
        description="All payments as 'Friends & Family'. After paying, ping your seller."
    ))

@bot.command()
async def cmds(ctx):
    cmds = ["!gardenps (admin)", "!pslist (admin)", "!prices", "!payment", "!cmds", "!ticket", "!close", "!delete", "!points", "!give", "!remove"]
    await ctx.send("**Commands:**\n" + "\n".join(cmds))

@bot.command()
async def ticket(ctx):
    await ctx.send("🎫 Use the buttons in the staff channel to open tickets.")

@bot.command()
async def close(ctx):
    if not isinstance(ctx.channel, discord.TextChannel):
        return await ctx.send("❌ Use in a ticket channel.")
    guild = ctx.guild
    await ctx.channel.set_permissions(guild.default_role, view_channel=False)
    for member in ctx.channel.members:
        if not member.guild_permissions.administrator:
            await ctx.channel.set_permissions(member, overwrite=None)
    await ctx.channel.edit(name="closed")
    # transcript
    tf = io.StringIO()
    async for m in ctx.channel.history(limit=1000, oldest_first=True):
        ts = m.created_at.strftime("%Y-%m-%d %H:%M:%S")
        auth = f"{m.author.name}#{m.author.discriminator}"
        cont = m.content or "[Attachment]"
        tf.write(f"[{ts}] {auth}: {cont}\n")
    tf.seek(0)
    file = discord.File(tf, filename=f"{ctx.channel.name}_transcript.txt")
    arch = bot.get_channel(STAFF_REWARDS_CHANNEL)
    if arch: await arch.send(f"📄 Transcript for `{ctx.channel.name}`", file=file)
    open_tickets[:] = [t for t in open_tickets if t["id"]!=ctx.channel.id]
    save_tickets()
    await ctx.send("🔒 Ticket closed and archived.")

@bot.command()
@commands.has_permissions(administrator=True)
async def delete(ctx):
    await ctx.send("🧹 Deleting in 3s…")
    await asyncio.sleep(3)
    await ctx.channel.delete()

@bot.command()
async def points(ctx, member: discord.Member=None):
    member = member or ctx.author
    pts = user_points.get(str(member.id),0)
    await ctx.send(f"📊 {member.mention} has **{pts}** points.")

@bot.command()
@commands.has_permissions(administrator=True)
async def give(ctx, amount: int, member: discord.Member):
    user_points[str(member.id)] = user_points.get(str(member.id),0) + amount
    save_points()
    await ctx.send(f"✅ Gave **{amount}** points to {member.mention}.")

@bot.command()
@commands.has_permissions(administrator=True)
async def remove(ctx, amount: int, member: discord.Member):
    user_points[str(member.id)] = user_points.get(str(member.id),0) - amount
    save_points()
    await ctx.send(f"✅ Removed **{amount}** points from {member.mention}.")

bot.run(TOKEN)
