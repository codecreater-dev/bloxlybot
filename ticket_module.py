import discord
from discord.ext import commands
import json
import os

# === CONFIGURATION CONSTANTS ===
# Role, channel and category IDs from your server
ROLE_SELLER_ID = 1383653061632983090  # @seller role
CATEGORY_TICKETS_ID = 1394578106127356036  # Category to create tickets under
LOG_CHANNEL_ID = 1394342185637515385  # Channel to log ticket creations and confirmations
CLAIM_MESSAGE_CHANNEL_ID = 1394342185637515385  # Channel where the original claim message lives
CLAIM_MESSAGE_ID = 1394370483545309234  # Message ID to repost for Claim Points tickets

# File to persist points data
POINTS_FILE = 'points.json'

def load_points():
    if os.path.exists(POINTS_FILE):
        with open(POINTS_FILE, 'r') as f:
            return json.load(f)
    return {}


def save_points(data):
    with open(POINTS_FILE, 'w') as f:
        json.dump(data, f, indent=2)


class TicketSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label='Claim Points', description='Open a Claim Points ticket'),
            discord.SelectOption(label='Proof of Points', description='Open a Proof of Points ticket'),
            discord.SelectOption(label='Stock', description='Open a Stock ticket (sellers only)'),
            discord.SelectOption(label='Support', description='Open a Support ticket (ban/kick reason)'),
        ]
        super().__init__(placeholder='Choose a ticket type…', min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        choice = self.values[0]
        guild = interaction.guild
        member = interaction.user
        # Permissions: only the user, seller role, and admins
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            member: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_messages=True),
        }
        seller_role = guild.get_role(ROLE_SELLER_ID)
        if seller_role:
            overwrites[seller_role] = discord.PermissionOverwrite(view_channel=True)
        # Create the ticket channel
        name = f"{member.name}-{choice.lower().replace(' ', '-')[:20]}"
        category = guild.get_channel(CATEGORY_TICKETS_ID)
        channel = await guild.create_text_channel(name, overwrites=overwrites, category=category)

        # Build the embed and view per ticket type
        if choice == 'Claim Points':
            # Repost the original message
            src = guild.get_channel(CLAIM_MESSAGE_CHANNEL_ID)
            try:
                orig = await src.fetch_message(CLAIM_MESSAGE_ID)
                await channel.send(f"<@&{ROLE_SELLER_ID}>")
                await channel.send(embed=orig.embeds[0])
            except Exception:
                await channel.send("⚠️ Unable to fetch original claim message.")
        elif choice == 'Proof of Points':
            embed = discord.Embed(
                title="Proof of Points",
                description="Please upload your proof image or add the customer below, then select how many points you want to claim.",
                color=0x00ffdd
            )
            # Dropdown for point amount
            select = discord.ui.Select(
                placeholder='Select points (1–10)',
                min_values=1,
                max_values=1,
                options=[discord.SelectOption(label=str(i), value=str(i)) for i in range(1, 11)]
            )
            view = discord.ui.View()
            view.add_item(select)
            # Confirm / Deny buttons
            view.add_item(discord.ui.Button(style=discord.ButtonStyle.success, label='Confirm'))
            view.add_item(discord.ui.Button(style=discord.ButtonStyle.danger, label='Deny'))
            await channel.send(embed=embed, view=view)
        elif choice == 'Stock':
            # Only seller role may open
            if seller_role not in member.roles:
                await interaction.response.send_message("❌ Only sellers can open Stock tickets.", ephemeral=True)
                await channel.delete()
                return
            embed = discord.Embed(
                title="Stock Request",
                description="Describe the stock request or inventory query here.",
                color=0xffc300
            )
            await channel.send(embed=embed)
        else:  # Support
            embed = discord.Embed(
                title="Support Ticket",
                description="Please explain your ban/kick issue or support request in detail.",
                color=0xff0055
            )
            await channel.send(embed=embed)

        # Log ticket creation
        log = guild.get_channel(LOG_CHANNEL_ID)
        await log.send(f"🆕 {member.mention} opened a **{choice}** ticket: {channel.mention}")

        # Confirm to user (ephemeral)
        await interaction.response.send_message(f"Ticket created: {channel.mention}", ephemeral=True)


class TicketManager(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name='ticket')
    async def ticket(self, ctx: commands.Context):
        """Open a ticket of various types."""
        view = discord.ui.View()
        view.add_item(TicketSelect())
        await ctx.send("Select a ticket type to open:", view=view)
        # Remove the user command for cleanliness
        await ctx.message.delete()

    @commands.command(name='points')
    @commands.has_role(ROLE_SELLER_ID)
    async def points(self, ctx: commands.Context, member: discord.Member = None):
        """Show total confirmed points for a user."""
        target = member or ctx.author
        data = load_points()
        pts = data.get(str(target.id), 0)
        await ctx.send(f"{target.mention} has **{pts}** point{'s' if pts != 1 else ''}.")


def setup(bot):
    bot.add_cog(TicketManager(bot))

# ticket_module.py

class TicketModule(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # …

# ticket_module.py (at the end of the file)

async def setup(bot):
    # register the cog (await the coroutine!)
    await bot.add_cog(TicketModule(bot))
    print("✅ [ticket_module] Cog setup() called, TicketModule added")

# === INTEGRATION INTO BLOXLYBOT ===
# 1. Place this file as 'ticket_module.py' alongside your bloxlybot's main script.
# 2. In your main bot file (e.g., 'bloxlybot.py' or 'bot.py'), add:
#
#     import ticket_module  # ensures Python can find the Cog
#     bot.load_extension('ticket_module')
#
# 3. Verify that 'points.json' exists (or will be created) in your working directory.
# 4. Restart bloxlybot—your ticket commands (!ticket, !points) are now live!
