import discord
from discord.ext import commands
import os
import json
from discord.ui import View, Select, Button

POINTS_FILE = "points.json"
REWARDS_FILE = "rewards.json"
STAFF_ROLE_ID = 1394346456546152528
REWARD_LOG_CHANNEL = 1394342185637515385
TICKET_CATEGORY_ID = 1394578106127356036

def load_points():
    if not os.path.exists(POINTS_FILE):
        with open(POINTS_FILE, "w") as f:
            json.dump({}, f)
    with open(POINTS_FILE, "r") as f:
        return json.load(f)

def save_points(data):
    with open(POINTS_FILE, "w") as f:
        json.dump(data, f, indent=2)

def load_rewards():
    with open(REWARDS_FILE, "r") as f:
        return json.load(f)

class RewardDropdown(Select):
    def __init__(self, user):
        self.user = user
        options = []
        points = load_points().get(str(user.id), 0)
        for reward in load_rewards():
            if points >= reward["points"]:
                options.append(discord.SelectOption(label=reward["label"], value=reward["slug"]))
        super().__init__(placeholder="Choose a reward to claim", options=options, min_values=1, max_values=1)

    async def callback(self, interaction: discord.Interaction):
        if interaction.user != self.user:
            await interaction.response.send_message("You can't select rewards for someone else.", ephemeral=True)
            return

        selected_slug = self.values[0]
        rewards = load_rewards()
        selected_reward = next((r for r in rewards if r["slug"] == selected_slug), None)

        if not selected_reward:
            await interaction.response.send_message("Invalid reward selection.", ephemeral=True)
            return

        view = ConfirmView(interaction.user, selected_reward)
        embed = discord.Embed(
            title="Confirm Reward Claim",
            description=f"You selected: **{selected_reward['label']}** ({selected_reward['points']} pts)",
            color=0x00ff00
        )
        await interaction.response.send_message(embed=embed, view=view)

class ConfirmView(View):
    def __init__(self, user, reward):
        super().__init__(timeout=None)
        self.user = user
        self.reward = reward

    @discord.ui.button(label="✅ Confirm", style=discord.ButtonStyle.success)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("Only you can confirm this reward.", ephemeral=True)
            return

        points = load_points()
        user_id = str(self.user.id)
        user_points = points.get(user_id, 0)

        if user_points < self.reward["points"]:
            await interaction.response.send_message("You no longer have enough points for this reward.", ephemeral=True)
            return

        points[user_id] = user_points - self.reward["points"]
        save_points(points)

        new_name = f"{self.reward['slug']}-{self.user.name}".lower()
        await interaction.channel.edit(name=new_name)

        await interaction.response.send_message(f"✅ Reward confirmed! {self.reward['points']} points deducted.")

    @discord.ui.button(label="❌ Cancel", style=discord.ButtonStyle.danger)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.user:
            await interaction.response.send_message("Only you can cancel this action.", ephemeral=True)
            return
        await interaction.response.send_message("Reward claim canceled.", ephemeral=True)

class TicketModule(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        channel = self.bot.get_channel(REWARD_LOG_CHANNEL)
        if channel:
            embed = discord.Embed(title="Claim", description="Claim your points here!", color=0x3498db)
            view = View()
            view.add_item(ClaimButton(self.bot))
            await channel.send(embed=embed, view=view)

class ClaimButton(Button):
    def __init__(self, bot):
        super().__init__(label="🎟️ Claim Points", style=discord.ButtonStyle.primary)
        self.bot = bot

    async def callback(self, interaction: discord.Interaction):
        if not any(role.id == STAFF_ROLE_ID for role in interaction.user.roles):
            await interaction.response.send_message("Only staff can use this button.", ephemeral=True)
            return

        overwrites = {
            interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True),
        }
        for role in interaction.guild.roles:
            if role.permissions.administrator:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True)

        ticket_channel = await interaction.guild.create_text_channel(
            name=f"ticket-{interaction.user.name}".lower(),
            overwrites=overwrites,
            category=discord.utils.get(interaction.guild.categories, id=TICKET_CATEGORY_ID)
        )

        await ticket_channel.edit(name=f"claim-{interaction.user.name}".lower())

        view = View()
        view.add_item(RewardDropdown(interaction.user))

        await ticket_channel.send(f"{interaction.user.mention}, select your reward from the dropdown below:", view=view)

async def setup(bot):
    await bot.add_cog(TicketModule(bot))
    print("✅ [ticket_module] Cog setup() called, TicketModule added")
