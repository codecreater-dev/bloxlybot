from discord.ext import commands

class TicketModule(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        # You can add listeners, vars, etc.

    # Example command
    @commands.command()
    async def ping(self, ctx):
        await ctx.send("Pong!")

async def setup(bot):
    await bot.add_cog(TicketModule(bot))
