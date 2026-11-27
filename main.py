import 【entity-discord¦canonical_name=discord】
from 【entity-discord¦canonical_name=discord】.ext import commands
import json
import os
import asyncio

intents = 【entity-discord¦canonical_name=discord】.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

try:
    with open("sticky.json", "r") as f:
        stickies = json.load(f)
except:
    stickies = {}

def save():
    with open("sticky.json", "w") as f:
        json.dump(stickies, f)

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    try:
        await bot.tree.sync()
        print("Slash synced")
    except Exception as e:
        print(e)

@bot.event
async def on_message(message):
    if message.author.bot:
        return
    if message.content.startswith("!"):
        await bot.process_commands(message)
        return
    cid = str(message.channel.id)
    if cid in stickies:
        try:
            old_id = stickies[cid].get("msg_id")
            if old_id:
                try:
                    old_msg = await message.channel.fetch_message(old_id)
                    await old_msg.delete()
                except:
                    pass
            new_msg = await message.channel.send(stickies[cid]["text"])
            stickies[cid]["msg_id"] = new_msg.id
            save()
        except Exception as e:
            print(e)
    await bot.process_commands(message)

@bot.command()
async def setsticky(ctx, *, text):
    stickies[str(ctx.channel.id)] = {"text": text, "msg_id": None}
    save()
    msg = await ctx.send(text)
    stickies[str(ctx.channel.id)]["msg_id"] = msg.id
    save()
    await ctx.send("Sticky set!")

@bot.command()
async def removesticky(ctx):
    cid = str(ctx.channel.id)
    if cid in stickies:
        try:
            old_id = stickies[cid].get("msg_id")
            if old_id:
                try:
                    old_msg = await ctx.channel.fetch_message(old_id)
                    await old_msg.delete()
                except:
                    pass
        except:
            pass
        del stickies[cid]
        save()
        await ctx.send("Sticky removed!")
    else:
        await ctx.send("No stickies set.")

@bot.command()
async def liststicky(ctx):
    cid = str(ctx.channel.id)
    if cid in stickies:
        await ctx.send(f"Sticky: {stickies[cid]['text']}")
    else:
        await ctx.send("No stickies set.")

@bot.tree.command(name="setsticky", description="Set a sticky message")
async def slash_setsticky(interaction: discord.Interaction, text: str):
    stickies[str(interaction.channel.id)] = {"text": text, "msg_id": None}
    save()
    msg = await interaction.channel.send(text)
    stickies[str(interaction.channel.id)]["msg_id"] = msg.id
    save()
    await interaction.response.send_message("Sticky set!", ephemeral=True)

bot.run(os.getenv("TOKEN"))
