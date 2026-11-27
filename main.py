import discord
from discord.ext import commands
import json
import os
import threading
import asyncio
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
scheduled = {}
schedule_id = 0

def parse_time(t):
    t = t.lower()
    if t.endswith("s"):
        return int(t[:-1])
    if t.endswith("m"):
        return int(t[:-1]) * 60
    if t.endswith("h"):
        return int(t[:-1]) * 3600
    return int(t)

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    await bot.tree.sync()

@bot.tree.command(name="setsticky", description="Met un message sticky")
async def slash_setsticky(interaction: discord.Interaction, text: str):
    channel = interaction.channel
    sticky_data[str(channel.id)] = {"text": text, "message_id": None}
    save_sticky(sticky_data)
    msg = await channel.send(text)
    sticky_data[str(channel.id)]["message_id"] = msg.id
    save_sticky(sticky_data)
    await interaction.response.send_message(f"Sticky mis dans {channel.mention}", ephemeral=True)

@bot.command(name="setsticky")
async def setsticky(ctx, *, text: str):
    channel = ctx.channel

    channel = ctx.channel
    sticky_data[str(channel.id)] = ...
    channel = ctx.channel
    sticky_data[str(channel.id)] = ...
    save_sticky(sticky_data)
    msg = await channel.send(text)
    sticky_data[str(channel.id)]["message_id"] = msg.id
    save_sticky(sticky_data)
    await ctx.send(f"Sticky set in {channel.mention} ✅")

@bot.command(name="removesticky")
async def removesticky(ctx, channel: discord.TextChannel):
    key = str(channel.id)
    if key in sticky_data:
        old_id = sticky_data[key].get("message_id")
        if old_id:
            try:
                old_msg = await channel.fetch_message(old_id)
                await old_msg.delete()
            except:
                pass
        del sticky_data[key]
        save_sticky(sticky_data)
        await ctx.send(f"Sticky removed from {channel.mention} ✅")
    else:
        await ctx.send(f"No sticky in {channel.mention}")

@bot.command(name="liststicky")
async def liststicky(ctx):
    if not sticky_data:
        await ctx.send("No stickies set.")
        return
    lines = []
    for cid, data in sticky_data.items():
        ch = bot.get_channel(int(cid))
        name = ch.mention if ch else cid
        lines.append(f"{name}: {data['text']}")
    await ctx.send("\n".join(lines))

@bot.command(name="schedule")
async def schedule(ctx, channel: discord.TextChannel, delay: str, *, text: str):
    global schedule_id
    schedule_id += 1
    sid = schedule_id
    seconds = parse_time(delay)
    scheduled[sid] = {"channel_id": channel.id, "text": text, "delay": delay}
    await ctx.send(f"Message #{sid} scheduled in {channel.mention} in {delay} ✅")
    await asyncio.sleep(seconds)
    if sid in scheduled:
        ch = bot.get_channel(channel.id)
        if ch:
            await ch.send(text)
        del scheduled[sid]

@bot.command(name="listschedule")
async def listschedule(ctx):
    if not scheduled:
        await ctx.send("No scheduled messages.")
        return
    lines = []
    for sid, data in scheduled.items():
        ch = bot.get_channel(data["channel_id"])
        name = ch.mention if ch else str(data["channel_id"])
        lines.append(f"#{sid} in {name} in {data['delay']}: {data['text']}")
    await ctx.send("\n".join(lines))

@bot.command(name="cancelschedule")
async def cancelschedule(ctx, sid: int):
    if sid in scheduled:
        del scheduled[sid]
        await ctx.send(f"Scheduled message #{sid} cancelled ✅")
    else:
        await ctx.send(f"No scheduled message #{sid}")

@bot.event
async def on_message(message):
    if message.author.bot:
        return
    await bot.process_commands(message)
    if message.content.startswith("!"):
        return
    key = str(message.channel.id)
    if key in sticky_data:
        old_id = sticky_data[key].get("message_id")
        if old_id:
            try:
                old_msg = await message.channel.fetch_message(old_id)
                await old_msg.delete()
            except:
                pass
        new_msg = await message.channel.send(sticky_data[key]["text"])
        sticky_data[key]["message_id"] = new_msg.id
        save_sticky(sticky_data)

bot.run(os.environ.get("TOKEN"))
