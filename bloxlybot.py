import io
import os
import discord
from discord.ext import commands, tasks
import random
import asyncio
import time

# Environment & State
TOKEN = os.getenv("TOKEN")
if not TOKEN:
    print("❌ ERROR: Bot token not found in environment variables.")
    exit(1)

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)
user_points = {}

# ====== CONFIG ======
PRIVATE_SERVER_LINKS = [
    # ... your server links ...
]
used_links = {}
REFRESH_TIME = 300  # 5 minutes
link_lock = asyncio.Lock()

VOUCHES_CHANNEL_ID      = 1378129031202865162
ORDER_CHANNEL_ID        = 1378128360278065358
PRICES_CHANNEL_ID       = 1379768871191318548
PRICES_MESSAGE_ID       = 1394163381442969630
STAFF_REWARDS_CHANNEL   = 1394342185637515385  # Channel for ticket embeds
STAFF_TICKETS_CATEGORY  = 1394578106127356036
SELLER_ROLE_ID          = 1383653061632983090
STAFF_ROLE_ID           = 1394346456546152528

# ====== HELPERS ======
def admin_only():
    async def predicate(ctx):
        if ctx.author.guild_permissions.administrator:
            return True
        await ctx.send("❌ You don't have access to this command.")
        return False
    return commands.check(predicate)

# ====== STARTUP EMBEDS ======
async def _refresh_ticket_embeds():
    try:
        channel = bot.get_channel(STAFF_REWARDS_CHANNEL)
        if channel is None:
            print(f"⚠️ Channel {STAFF_REWARDS_CHANNEL} not found or inaccessible.")
            return

        # Delete previous bot embeds
        async for msg in channel.history(limit=100):
            if msg.author == bot.user and msg.embeds:
                try:
                    await msg.delete()
                except discord.Forbidden:
                    pass

        # Send fresh ticket embeds
        await channel.send(
            embed=discord.Embed(
                title="🎯 Claim Points",
                description="Click the button below to open a ticket and claim points.",
                color=0x2ecc71
            ),
            view=ClaimButton()
        )
        await channel.send(
            embed=discord.Embed(
                title="📷 Proof of Points",
                description="Submit image proof or refer a customer in your ticket.",
                color=0x3498db
            ),
            view=ProofButton()
        )
        await channel.send(
            embed=discord.Embed(
                title="📦 Stock (Sellers Only)",
                description="Only sellers can open stock tickets.",
                color=0x95a5a6
            ),
            view=StockButton()
        )
        await channel.send(
            embed=discord.Embed(
                title="🛠️ Support / Ban Appeal",
                description="Open this ticket for bans, kicks, or help.",
                color=0xe74c3c
            ),
            view=SupportButton()
        )
    except Exception as e:
        print("❌ Failed to refresh ticket embeds:", e)

# ====== BACKGROUND TASK ======@tasks.loop(seconds=60)
async def clean_used_links():
    now = time.time()
    for link in list(used_links):
        if now - used_links[link] > REFRESH_TIME:
            del used_links[link]

# ====== EVENTS ======@bot.event
async def on_ready():
    await bot.wait_until_ready()
    print(f'✅ Bot is online as {bot.user} (ID: {bot.user.id})')
    clean_used_links.start()
    await _refresh_ticket_embeds()

# ====== VIEW CLASSES ======
class ClaimButton(discord.ui.View):
    @discord.ui.button(label="Open Claim Ticket", style=discord.ButtonStyle.green)
    async def open_claim(self, interaction: discord.Interaction, button: discord.ui.Button):
        await create_ticket_channel(interaction, "claim")

class ProofButton(discord.ui.View):
    @discord.ui.button(label="Open Proof Ticket", style=discord.ButtonStyle.blurple)
    async def open_proof(self, interaction: discord.Interaction, button: discord.ui.Button):
        await create_ticket_channel(interaction, "proof")

class StockButton(discord.ui.View):
    @discord.ui.button(label="Open Stock Ticket", style=discord.ButtonStyle.gray)
    async def open_stock(self, interaction: discord.Interaction, button: discord.ui.Button):
        if SELLER_ROLE_ID not in [r.id for r in interaction.user.roles]:
            return await interaction.response.send_message("❌ Only sellers can open stock tickets.", ephemeral=True)
        await create_ticket_channel(interaction, "stock")

class SupportButton(discord.ui.View):
    @discord.ui.button(label="Open Support Ticket", style=discord.ButtonStyle.red)
    async def open_support(self, interaction: discord.Interaction, button: discord.ui.Button):
        await create_ticket_channel(interaction, "support")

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
    async def select_callback(self, interaction: discord.Interaction, select: discord.ui.Select):
        if interaction.user.id != self.user_id:
            return await interaction.response.send_message("❌ Only the ticket creator can select points.", ephemeral=True)
        value = int(select.values[0])
        await interaction.response.send_message(f"⏳ You selected **{value}** points. Waiting for admin...", view=PointConfirmButtons(self.user_id, value))

class PointConfirmButtons(discord.ui.View):
    def __init__(self, user_id, value):
        super().__init__(timeout=None)
        self.user_id = user_id
        self.value = value

    @discord.ui.button(label="✅ Confirm", style=discord.ButtonStyle.green)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("❌ Only admins can confirm.", ephemeral=True)
        user_points[self.user_id] = user_points.get(self.user_id, 0) + self.value
        await interaction.response.send_message(f"✅ {self.value} points confirmed for <@{self.user_id}>. Total: **{user_points[self.user_id]}**.")

    @discord.ui.button(label="❌ Deny", style=discord.ButtonStyle.red)
    async def deny(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("❌ Only admins can deny.", ephemeral=True)
        await interaction.response.send_message("❌ Request denied.")

# ====== TICKET CREATION ======async def create_ticket_channel(interaction: discord.Interaction, ticket_type: str):
    guild = interaction.guild
    category = discord.utils.get(guild.categories, id=STAFF_TICKETS_CATEGORY)
    if not category:
        return await interaction.response.send_message("❌ Ticket category not found.", ephemeral=True)
    staff_role = discord.utils.get(guild.roles, id=STAFF_ROLE_ID)
    if not staff_role:
        return await interaction.response.send_message("❌ Staff role not found.", ephemeral=True)
    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        interaction.user: discord.PermissionOverwrite(view_channel=True),
        staff_role: discord.PermissionOverwrite(view_channel=True)
    }
    if ticket_type == "stock":
        seller_role = discord.utils.get(guild.roles, id=SELLER_ROLE_ID)
        if not seller_role:
            return await interaction.response.send_message("❌ Seller role not found.", ephemeral=True)
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True),
            seller_role: discord.PermissionOverwrite(view_channel=True)
        }
    channel = await guild.create_text_channel(name=f"{interaction.user.name.lower()}-{ticket_type}", category=category, overwrites=overwrites)
    await interaction.response.send_message(f"✅ Ticket created: {channel.mention}", ephemeral=True)
    if ticket_type == "claim":
        # ... claim logic ...
        pass
    elif ticket_type == "proof":
        await channel.send(f"**{interaction.user.mention}**, send proof or refer a customer.")
        await channel.send("Select points:", view=PointDropdown(interaction.user.id))
    elif ticket_type == "support":
        await channel.send(f"**{interaction.user.mention}**, please explain your issue.")

# ====== COMMANDS ======
@bot.command()
async def ticket(ctx):
    try:
        await ctx.message.delete()
    except discord.Forbidden:
        pass
    # The embeds will live in STAFF_REWARDS_CHANNEL instead
    await ctx.send("✅ Ticket menu refreshed in staff channel.")

@bot.command()
async def close(ctx):
    # ... unchanged close logic ...
    pass

@bot.command()
async def delete(ctx):
    # ... unchanged delete logic ...
    pass

@bot.command()
async def points(ctx, member: discord.Member = None):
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
