from flask import Flask
from threading import Thread
import discord
from discord.ext import commands, tasks
import requests
import random

# --- Keep-alive server ---
app = Flask('')

@app.route('/')
def home():
    return "Bot is alive!"

def run_flask():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run_flask)
    t.start()

keep_alive()
# ----------------------

class MilestoneBot:
    def __init__(self, token, place_id):
        self.bot = commands.Bot(command_prefix='!', intents=discord.Intents.all())
        self.token = token
        self.place_id = place_id
        self.universe_id = None
        self.target_channel = None
        self.is_running = False
        self.current_visits = 0
        self.milestone_goal = 3358  # initial milestone

        self.setup_events()
        self.setup_commands()

    def setup_events(self):
        @self.bot.event
        async def on_ready():
            print(f'Bot logged in as {self.bot.user}')

    def setup_commands(self):
        @self.bot.command(name='startms')
        async def start_milestone(ctx):
            if self.is_running:
                await ctx.send("Milestone bot is already running.")
                return
            self.target_channel = ctx.channel
            self.is_running = True
            if not self.milestone_loop.is_running():
                self.milestone_loop.start()
            await ctx.send("Milestone bot started - made by PAWINCEE-")

        @self.bot.command(name='stopms')
        async def stop_milestone(ctx):
            if not self.is_running:
                await ctx.send("Milestone bot is not running.")
                return
            self.is_running = False
            if self.milestone_loop.is_running():
                self.milestone_loop.cancel()
            await ctx.send("Milestone bot stopped.")

    def get_universe_id(self):
        """Fetch Universe ID from Place ID for accurate API calls."""
        try:
            url = f"https://apis.roblox.com/universes/v1/places/{self.place_id}/universe"
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                self.universe_id = data.get("universeId")
                print(f"Fetched Universe ID: {self.universe_id}")
        except Exception as e:
            print(f"Error fetching Universe ID: {e}")

    def get_total_players(self):
        """Get total players across all public servers (true total)."""
        if not self.universe_id:
            self.get_universe_id()
            if not self.universe_id:
                return 0

        total_players = 0
        cursor = None

        while True:
            url = f"https://games.roblox.com/v1/games/{self.universe_id}/servers/Public?sortOrder=Asc&limit=100"
            if cursor:
                url += f"&cursor={cursor}"

            try:
                response = requests.get(url, timeout=10)
                if response.status_code != 200:
                    print(f"Server API failed: {response.status_code}")
                    break
                data = response.json()

                for server in data.get("data", []):
                    total_players += server.get("playing", 0)

                cursor = data.get("nextPageCursor")
                if not cursor:
                    break
            except Exception as e:
                print(f"Error fetching server data: {e}")
                break

        return total_players

    def get_total_visits(self):
        """Get total visits from the main Games API."""
        if not self.universe_id:
            self.get_universe_id()
            if not self.universe_id:
                return 0
        try:
            url = f"https://games.roblox.com/v1/games?universeIds={self.universe_id}"
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if "data" in data and len(data["data"]) > 0:
                    visits = data["data"][0].get("visits", 0)
                    return visits
        except Exception as e:
            print(f"Error fetching total visits: {e}")
        return 0

    @tasks.loop(seconds=10)
    async def milestone_loop(self):
        if not self.target_channel or not self.is_running:
            return

        # Get accurate total players and visits
        playing = self.get_total_players()
        visits = self.get_total_visits()

        if visits > 0:
            self.current_visits = visits
            if visits >= self.milestone_goal:
                self.milestone_goal = visits + random.choice([100, 150])
                print(f"Milestone reached! New goal: {self.milestone_goal}")

        message = f"""--------------------------------------------------
👤🎮 Active players: {playing}
--------------------------------------------------
👥 Visits: {visits:,}
🎯 Next milestone: {visits:,}/{self.milestone_goal:,}
--------------------------------------------------"""

        await self.target_channel.send(message)
        print(f"Sent milestone update: {playing} players, {visits:,} visits")

    def run(self):
        self.bot.run(self.token)

# --- Start bot ---
if __name__ == "__main__":
    TOKEN = "YOUR_DISCORD_BOT_TOKEN"  # replace with your token
    PLACE_ID = "125760703264498"      # replace with your Roblox Place ID
    bot_instance = MilestoneBot(TOKEN, PLACE_ID)
    bot_instance.run()
