import io
import os
import discord
from discord.ext import commands
import random
import asyncio
import time
import datetime
import re
# Bot token from environment variable
TOKEN = os.getenv("TOKEN")
if not TOKEN:
    print("❌ ERROR: Bot token not found in environment variables.")
    print("Please set the TOKEN environment variable with your Discord bot token.")
    exit(1)
# Bot setup with intents
intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)
# ============================================================================
# CONFIGURATION - Replace these IDs with your actual Discord channel/category IDs
# ============================================================================
# Ticket System Configuration
TICKET_CATEGORY_ID = 1378491378518200394      # Category where tickets will be created
ARCHIVE_CHANNEL_ID = 1386706251030855740      # Channel where ticket transcripts are sent
SETUP_CHANNEL_ID = 1378128360278065358        # Channel where you'll run !setup
# Other Channel IDs
VOUCHES_CHANNEL_ID = 1378129031202865162      # Channel where vouches are posted
ORDER_CHANNEL_ID = 1378128360278065358        # Channel for order notifications
PRICES_CHANNEL_ID = 1379768871191318548      # Channel containing prices message
PRICES_MESSAGE_ID = 1394163381442969630      # Specific message ID for prices
# Private Server Links (Roblox)
PRIVATE_SERVER_LINKS = [
    "https://www.roblox.com/share?code=424aed961ebc7b408314f988ab972c83&type=Server",
    "https://www.roblox.com/share?code=069cfe93de249e43b7418a5f5a2b6e47&type=Server",
    "https://www.roblox.com/share?code=d764f58b7fb07b45a4082f42f91e4cea&type=Server",
    "https://www.roblox.com/share?code=75f1868a53b6494a8c83b13f680da795&type=Server",
    "https://www.roblox.com/share?code=c666e696254f4c46bcdb611068df3a21&type=Server",
    "https://www.roblox.com/share?code=7078cd67eca6cb409d3085592ddc8115&type=Server",
]
# Timing Configuration
REFRESH_TIME = 300  # 5 minutes for private server links
MESSAGE_DELETE_DELAY = 5  # 5 seconds for auto-delete messages
# Global variables
used_links = {}
# ============================================================================
# ADMIN PERMISSION DECORATOR
# ============================================================================
def admin_only():
    """Decorator that allows only admins to use commands, except for 'payment' and 'prices'"""
    async def predicate(ctx):
        # Allow everyone to use payment and prices commands
        if ctx.command.name in ["payment", "prices"]:
            return True
        # Check if user has admin permissions
        if ctx.author.guild_permissions.administrator:
            return True
        await ctx.send("❌ You don't have access to this command.")
        return False
    return commands.check(predicate)
# ============================================================================
# TICKET SYSTEM CLASSES
# ============================================================================
class TicketModal(discord.ui.Modal, title="Create Ticket"):
    """Modal form that appears when user selects ticket type"""
    
    def __init__(self, ticket_type):
        super().__init__()
        self.ticket_type = ticket_type
        
        # Set different input fields based on ticket type
        if ticket_type == "Support":
            self.product_service = discord.ui.TextInput(
                label="Support",
                placeholder="For support or middleman",
                required=True,
                max_length=100
            )
        else:  # Shop ticket
            self.product_service = discord.ui.TextInput(
                label="Product/Service Request",
                placeholder="Describe what you need (e.g., logo design, website, etc.)",
                required=True,
                max_length=100
            )
        
        # Add the input field to the modal
        self.add_item(self.product_service)
        
        # Payment option input field - now optional
        self.payment_option = discord.ui.TextInput(
            label="Payment Option (Optional)",
            placeholder="Enter your preferred payment method",
            required=False,
            max_length=100
        )
        self.add_item(self.payment_option)
        
        # Verification info - now required
        self.verification_info = discord.ui.TextInput(
            label="Verification Info",
            placeholder="Please provide verification details",
            required=True,
            max_length=200
        )
        self.add_item(self.verification_info)
    async def on_submit(self, interaction: discord.Interaction):
        """Handles ticket creation when modal is submitted"""
        try:
            # Create channel name from product/service request only
            channel_name = re.sub(r'[^a-zA-Z0-9\s]', '', self.product_service.value)
            channel_name = re.sub(r'\s+', '-', channel_name.strip().lower())
            channel_name = channel_name[:30]  # Limit to 30 characters
            
            # Get guild and ticket category
            guild = interaction.guild
            category = discord.utils.get(guild.categories, id=TICKET_CATEGORY_ID)
            
            if not category:
                # Still try to create ticket even if category not found
                ticket_channel = await guild.create_text_channel(
                    name=channel_name,
                    topic=f"Ticket opened by {interaction.user.display_name}"
                )
            else:
                # Create the ticket channel
                ticket_channel = await guild.create_text_channel(
                    name=channel_name,
                    category=category,
                    topic=f"Ticket opened by {interaction.user.display_name}"
                )
            
            # Set channel permissions
            await ticket_channel.set_permissions(guild.default_role, view_channel=False)  # Hide from everyone
            await ticket_channel.set_permissions(
                interaction.user, 
                view_channel=True, 
                send_messages=True, 
                attach_files=True,
                embed_links=True
            )
            
            # Give all administrators access to the ticket
            for member in guild.members:
                if member.guild_permissions.administrator:
                    await ticket_channel.set_permissions(
                        member, 
                        view_channel=True, 
                        send_messages=True,
                        manage_messages=True
                    )
            
            # Create and send ticket information embed with larger, more spread out format
            embed = discord.Embed(
                title=f"🎫 {self.ticket_type} Ticket",
                description=f"**Opened by:** {interaction.user.mention}\n**Created:** {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n" + "─" * 50,
                color=0x00ff90
            )
            # Set field name based on ticket type
            field_name = "📋 Support" if self.ticket_type == "Support" else "📋 Product/Service Request"
            embed.add_field(
                name=field_name, 
                value=f"```\n{self.product_service.value}\n```", 
                inline=False
            )
            
            # Only add payment field if provided
            if self.payment_option.value:
                embed.add_field(
                    name="💳 Payment Method", 
                    value=f"```\n{self.payment_option.value}\n```", 
                    inline=False
                )
            
            embed.add_field(
                name="🔐 Verification Information", 
                value=f"```\n{self.verification_info.value}\n```", 
                inline=False
            )
            embed.add_field(
                name="📖 Instructions", 
                value="**• Use `!prices` to check current prices**\n**• Use `!payment` for payment information**\n**• Ping a seller for assistance**", 
                inline=False
            )
            
            await ticket_channel.send(embed=embed)
            
            # Send welcome message and control buttons
            welcome_message = await ticket_channel.send(
                f"{interaction.user.mention} Welcome to your {self.ticket_type.lower()} ticket! Please follow the instructions above or ping a seller for assistance.",
                view=TicketControls()
            )
            
            # Immediately direct user to ticket and close popup
            await interaction.response.send_message(
                f"✅ {ticket_channel.mention}",
                ephemeral=True
            )
            
            # Reset the dropdown to "Select a ticket type..." after successful ticket creation
            try:
                # Get the original message and reset the dropdown
                original_message = interaction.message
                reset_view = TicketDropdownView()
                await original_message.edit(view=reset_view)
            except:
                pass  # If we can't reset it, that's okay
            
        except Exception as e:
            print(f"❌ Error creating ticket: {e}")
            # Even if there's an error, try to direct user somewhere
            try:
                await interaction.response.send_message(
                    "Please contact an admin for assistance.",
                    ephemeral=True
                )
            except:
                pass
class TicketDropdown(discord.ui.Select):
    """Dropdown menu for selecting ticket type"""
    
    def __init__(self):
        options = [
            discord.SelectOption(
                label="🛒 Shop",
                description="Purchase products or services",
                value="shop"
            ),
            discord.SelectOption(
                label="🛠️ Support",
                description="Get help or technical support",
                value="support"
            )
        ]
        super().__init__(
            placeholder="Select a ticket type...",
            options=options,
            min_values=1,
            max_values=1
        )
    async def callback(self, interaction: discord.Interaction):
        """Opens the ticket modal when user selects from dropdown"""
        ticket_type = "Shop" if self.values[0] == "shop" else "Support"
        await interaction.response.send_modal(TicketModal(ticket_type))
class TicketDropdownView(discord.ui.View):
    """View containing the ticket dropdown menu"""
    
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketDropdown())
class TicketControls(discord.ui.View):
    """Control buttons for ticket management"""
    
    def __init__(self):
        super().__init__(timeout=None)
    @discord.ui.button(label="🔒 Close Ticket", style=discord.ButtonStyle.red)
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Closes the ticket (anyone can use this)"""
        try:
            channel = interaction.channel
            
            # Rename channel to indicate it's closed
            new_name = f"closed-{channel.name}"
            await channel.edit(name=new_name)
            
            # Remove access for non-admin users
            for member in channel.members:
                if not member.guild_permissions.administrator and member != interaction.guild.me:
                    await channel.set_permissions(member, view_channel=False)
            
            # Send closure confirmation with separate delete and save transcript buttons
            embed = discord.Embed(
                title="🔒 Ticket Closed",
                description=f"Ticket closed by {interaction.user.mention}",
                color=0xff0000,
                timestamp=datetime.datetime.now()
            )
            
            await interaction.response.send_message(embed=embed, view=ClosedTicketView())
            
        except Exception as e:
            print(f"❌ Error closing ticket: {e}")
            await interaction.response.send_message(
                "❌ An error occurred while closing the ticket.",
                ephemeral=True
            )
class ClosedTicketView(discord.ui.View):
    """View with separate delete and save transcript buttons for closed tickets (admin only)"""
    
    def __init__(self):
        super().__init__(timeout=None)
    @discord.ui.button(label="📄 Save Transcript", style=discord.ButtonStyle.primary)
    async def save_transcript(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Saves transcript without deleting the ticket (admin only)"""
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message(
                "❌ Only administrators can save transcripts.",
                ephemeral=True
            )
            return
        
        try:
            channel = interaction.channel
            
            # Generate transcript
            transcript = f"Ticket Transcript - {channel.name}\n"
            transcript += f"Created: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            transcript += "=" * 50 + "\n\n"
            
            # Get messages from the channel
            messages = []
            async for message in channel.history(limit=None, oldest_first=True):
                timestamp = message.created_at.strftime('%Y-%m-%d %H:%M:%S')
                content = message.content or "[No content]"
                if message.embeds:
                    content += f" [Embed: {message.embeds[0].title or 'No title'}]"
                messages.append(f"[{timestamp}] {message.author.display_name}: {content}")
            
            transcript += "\n".join(messages)
            
            # Send transcript to archive channel
            archive_channel = interaction.guild.get_channel(ARCHIVE_CHANNEL_ID)
            if archive_channel:
                # Create a text file with the transcript
                transcript_file = io.StringIO(transcript)
                file = discord.File(transcript_file, filename=f"transcript-{channel.name}.txt")
                
                embed = discord.Embed(
                    title="📄 Ticket Transcript",
                    description=f"Transcript for {channel.name}",
                    color=0x0099ff,
                    timestamp=datetime.datetime.now()
                )
                
                await archive_channel.send(embed=embed, file=file)
                
                await interaction.response.send_message(
                    "✅ Transcript saved successfully!",
                    ephemeral=True
                )
            else:
                await interaction.response.send_message(
                    "❌ Archive channel not found.",
                    ephemeral=True
                )
            
        except Exception as e:
            print(f"❌ Error saving transcript: {e}")
            await interaction.response.send_message(
                f"❌ Error saving transcript: {str(e)}",
                ephemeral=True
            )
    @discord.ui.button(label="🗑️ Delete Ticket", style=discord.ButtonStyle.danger)
    async def delete_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        """Deletes the ticket immediately (admin only)"""
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message(
                "❌ Only administrators can delete tickets.",
                ephemeral=True
            )
            return
        
        try:
            channel = interaction.channel
            
            # Confirm deletion
            await interaction.response.send_message(
                "✅ Deleting ticket in 5 seconds...",
                ephemeral=True
            )
            
            # Wait 5 seconds then delete the channel
            await asyncio.sleep(5)
            await channel.delete()
            
        except Exception as e:
            print(f"❌ Error deleting ticket: {e}")
            await interaction.response.send_message(
                f"❌ Error deleting ticket: {str(e)}",
                ephemeral=True
            )
# ============================================================================
# BACKGROUND TASKS
# ============================================================================
async def clean_used_links():
    """Background task that cleans expired private server links every minute"""
    while True:
        try:
            now = time.time()
            # Remove expired links
            for link in list(used_links.keys()):
                if now - used_links[link] > REFRESH_TIME:
                    del used_links[link]
            await asyncio.sleep(60)  # Check every minute
        except Exception as e:
            print(f"❌ Error in clean_used_links: {e}")
            await asyncio.sleep(60)
# ============================================================================
# BOT COMMANDS
# ============================================================================
@bot.command(name='setup')
@admin_only()
async def setup_ticket_system(ctx):
    """Sets up the ticket system with dropdown menu"""
    try:
        # Only allow in the setup channel
        if ctx.channel.id != SETUP_CHANNEL_ID:
            await ctx.send("❌ This command can only be used in the setup channel.")
            return
        # Create the ticket system embed
        embed = discord.Embed(
            title="🎫 Ticket System",
            description="Select a ticket type below to get started:",
            color=0x00ff90
        )
        embed.add_field(
            name="🛒 Shop",
            value="For purchasing products or services",
            inline=True
        )
        embed.add_field(
            name="🛠️ Support",
            value="For technical support or help",
            inline=True
        )
        embed.set_footer(text="Click the dropdown below to create a ticket")
        # Send the embed with the dropdown view
        await ctx.send(embed=embed, view=TicketDropdownView())
        
        # Delete the setup command
        await ctx.message.delete()
        
    except Exception as e:
        print(f"❌ Error setting up ticket system: {e}")
        await ctx.send(f"❌ Error setting up ticket system: {str(e)}")
@bot.command(name='prices')
async def show_prices(ctx):
    """Shows current prices (available to everyone)"""
    try:
        # Try to get the prices message from the specified channel
        prices_channel = bot.get_channel(PRICES_CHANNEL_ID)
        if prices_channel:
            try:
                prices_message = await prices_channel.fetch_message(PRICES_MESSAGE_ID)
                if prices_message:
                    # Forward the prices message content
                    embed = discord.Embed(
                        title="💰 Current Prices",
                        description=prices_message.content,
                        color=0x00ff90
                    )
                    await ctx.send(embed=embed)
                    return
            except discord.NotFound:
                pass
        
        # Fallback prices if message not found
        embed = discord.Embed(
            title="💰 Current Prices",
            description="Please contact an admin for current pricing information.",
            color=0x00ff90
        )
        await ctx.send(embed=embed)
        
    except Exception as e:
        print(f"❌ Error showing prices: {e}")
        await ctx.send("❌ Error retrieving prices. Please try again later.")
@bot.command(name='payment')
async def show_payment_info(ctx):
    """Shows payment information (available to everyone)"""
    try:
        embed = discord.Embed(
            title="💳 Payment Information",
            description="We accept the following payment methods:",
            color=0x00ff90
        )
        embed.add_field(
            name="PayPal",
            value="Secure online payments",
            inline=True
        )
        embed.add_field(
            name="CashApp",
            value="Quick mobile payments",
            inline=True
        )
        embed.set_footer(text="Please specify your preferred payment method when creating a ticket")
        
        await ctx.send(embed=embed)
        
    except Exception as e:
        print(f"❌ Error showing payment info: {e}")
        await ctx.send("❌ Error retrieving payment information. Please try again later.")
@bot.command(name='ps')
@admin_only()
async def get_private_server(ctx):
    """Provides a private server link (admin only)"""
    try:
        # Find an unused link or use the oldest used one
        now = time.time()
        available_links = [link for link in PRIVATE_SERVER_LINKS if link not in used_links or now - used_links[link] > REFRESH_TIME]
        
        if available_links:
            selected_link = random.choice(available_links)
        else:
            # All links used recently, pick the oldest one
            oldest_link = min(used_links.keys(), key=lambda x: used_links[x])
            selected_link = oldest_link
        
        # Mark link as used
        used_links[selected_link] = now
        
        # Send the link
        embed = discord.Embed(
            title="🎮 Private Server Link",
            description=f"[Click here to join]({selected_link})",
            color=0x00ff90
        )
        embed.set_footer(text="Link will refresh in 5 minutes")
        
        message = await ctx.send(embed=embed)
        
        # Delete the message after the specified delay
        await asyncio.sleep(MESSAGE_DELETE_DELAY)
        await message.delete()
        
    except Exception as e:
        print(f"❌ Error getting private server link: {e}")
        await ctx.send("❌ Error retrieving private server link. Please try again later.")

@bot.command(name='vouch')
@admin_only()
async def add_vouch(ctx, member: discord.Member, *, vouch_text):
    """Adds a vouch for a member (admin only)"""
    try:
        vouches_channel = bot.get_channel(VOUCHES_CHANNEL_ID)
        if not vouches_channel:
            await ctx.send("❌ Vouches channel not found.")
            return
        
        embed = discord.Embed(
            title="✅ New Vouch",
            description=vouch_text,
            color=0x00ff90,
            timestamp=datetime.datetime.now()
        )
        embed.set_author(
            name=member.display_name,
            icon_url=member.avatar.url if member.avatar else member.default_avatar.url
        )
        embed.set_footer(text=f"Vouched by {ctx.author.display_name}")
        
        await vouches_channel.send(embed=embed)
        await ctx.send(f"✅ Vouch added for {member.mention}")
        
    except Exception as e:
        print(f"❌ Error adding vouch: {e}")
        await ctx.send("❌ Error adding vouch. Please try again later.")

@bot.command(name="close")
async def manual_close(ctx):
    """Allows anyone to close their ticket manually using a command"""
    channel = ctx.channel
    if not channel.name.startswith("closed"):
        await channel.edit(name=f"closed-{channel.name}")
    
    # Remove all non-admin users from viewing the channel
    for member in channel.members:
        if not member.guild_permissions.administrator and member != ctx.guild.me:
            await channel.set_permissions(member, view_channel=False)

    embed = discord.Embed(
        title="🔒 Ticket Closed",
        description=f"Ticket closed by {ctx.author.mention}",
        color=0xff0000
    )
    await ctx.send(embed=embed, view=ClosedTicketView())

@bot.command(name="delete")
@commands.has_permissions(administrator=True)
async def manual_delete(ctx):
    """Admin-only: deletes ticket and saves transcript"""
    try:
        channel = ctx.channel

        # Create transcript
        transcript = f"Transcript - {channel.name}\n" + "=" * 50 + "\n\n"
        async for msg in channel.history(limit=None, oldest_first=True):
            ts = msg.created_at.strftime('%Y-%m-%d %H:%M:%S')
            transcript += f"[{ts}] {msg.author.display_name}: {msg.content}\n"

        archive = ctx.guild.get_channel(ARCHIVE_CHANNEL_ID)
        if archive:
            file = discord.File(io.StringIO(transcript), filename=f"{channel.name}.txt")
            embed = discord.Embed(title="📄 Ticket Transcript", description=f"From `{channel.name}`", color=0x00ff90)
            await archive.send(embed=embed, file=file)

        await ctx.send("🗑️ Deleting ticket...")
        await asyncio.sleep(3)
        await channel.delete()

    except Exception as e:
        await ctx.send(f"❌ Failed to delete ticket: {e}")

# ============================================================================
# BOT EVENTS
# ============================================================================
@bot.event
async def on_ready():
    """Event triggered when bot is ready"""
    print(f"✅ Bot is ready! Logged in as {bot.user}")
    print(f"Bot ID: {bot.user.id}")
    print(f"Guild count: {len(bot.guilds)}")
    
    # Add persistent views for ticket system
    bot.add_view(TicketDropdownView())
    bot.add_view(TicketControls())
    bot.add_view(ClosedTicketView())
    
    # Start background task
    bot.loop.create_task(clean_used_links())
    
    # Sync slash commands if needed
    try:
        await bot.tree.sync()
        print("✅ Slash commands synced successfully")
    except Exception as e:
        print(f"❌ Failed to sync slash commands: {e}")
@bot.event
async def on_command_error(ctx, error):
    """Global error handler for commands"""
    if isinstance(error, commands.CheckFailure):
        # This is handled by the admin_only decorator
        return
    elif isinstance(error, commands.CommandNotFound):
        return  # Ignore unknown commands
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"❌ Missing required argument: {error.param.name}")
    elif isinstance(error, commands.BadArgument):
        await ctx.send(f"❌ Invalid argument: {str(error)}")
    else:
        print(f"❌ Unexpected error in command {ctx.command}: {error}")
        await ctx.send("❌ An unexpected error occurred. Please try again later.")
@bot.event
async def on_error(event, *args, **kwargs):
    """Global error handler for events"""
    import traceback
    print(f"❌ Error in event {event}:")
    print(traceback.format_exc())
# ============================================================================
# MAIN EXECUTION
# ============================================================================
if __name__ == "__main__":
    # Run the bot
    try:
        bot.run(TOKEN)
    except KeyboardInterrupt:
        print("\n🛑 Bot shutdown requested by user")
    except Exception as e:
        print(f"❌ Fatal error: {e}")