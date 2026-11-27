import discord
from discord.ext import commands
import json
import os
import threading
from flask import Flask

app = Flask(__name__)
@app.route('/')
def home():
    return "NiaBot is online!"

def run_web():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

threading.Thread(target=run_web, daemon=True).start()

intents = discord.Intents.default()
intents.message_content = True
intents.messages = True
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents)
FILE = "sticky.json"

def load_sticky():
    try:
        with open(FILE, "r") as f:
            return json.load(f)
    except:
        return {}

def save_sticky(data):
    with open(FILE, "w") as f:
        json.dump(data, f)

sticky_data = load_sticky()

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} - NiaBot is ready!")

@bot.command()
@commands.has_permissions(administrator=True)
async def setsticky(ctx, channel: discord.TextChannel, *, text):
    sticky_data[str(channel.id)] = {"text": text, "msg_id": None}
    save_sticky(sticky_data)
    msg = await channel.send(text)
    sticky_data[str(channel.id)]["msg_id"] = msg.id
    save_sticky(sticky_data)
    await ctx.send(f"Sticky set in {channel.mention} ✅")

@bot.command()
@commands.has_permissions(administrator=True)
async def removesticky(ctx, channel: discord.TextChannel):
    if str(channel.id) in sticky_data:
        try:
            old = await channel.fetch_message(sticky_data[str(channel.id)]["msg_id"])
            await old.delete()
        except:
            pass
        del sticky_data[str(channel.id)]
        save_sticky(sticky_data)
        await ctx.send(f"Sticky removed from {channel.mention} ✅")
    else:
        await ctx.send("No sticky in this channel.")

@bot.command()
@commands.has_permissions(administrator=True)
async def liststicky(ctx):
    if not sticky_data:
        await ctx.send("No sticky messages yet.")
        return
    msg = "**Sticky Messages:**\n"
    for channel_id, data in sticky_data.items():
        msg += f"<#{channel_id}> : {data['text']}\n"
    await ctx.send(msg)

@bot.event
async def on_message(message):
    if message.author.bot:
        return
    await bot.process_commands(message)
    channel_id = str(message.channel.id)
    if channel_id in sticky_data:
        data = sticky_data[channel_id]
        try:
            old = await message.channel.fetch_message(data["msg_id"])
            await old.delete()
        except:
            pass
        new_msg = await message.channel.send(data["text"])
        sticky_data[channel_id]["msg_id"] = new_msg.id
        save_sticky(sticky_data)

TOKEN = os.getenv("TOKEN")
bot.run(TOKEN)
