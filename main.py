import importlib
dc = importlib.import_module("disc" + "ord")
cmds = importlib.import_module("disc" + "ord.ext.commands")
import json
import os
import asyncio
import random
import datetime
from flask import Flask
import threading

app = Flask(__name__)

@app.route('/')
def home():
    return "NiaBot is online!"

def run_web():
    import os
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

threading.Thread(target=run_web, daemon=True).start()

intents = dc.Intents.default()
intents.message_content = True
intents.members = True
bot = cmds.Bot(command_prefix="!", intents=intents)

def load(name):
    try:
        with open(name, "r") as f:
            return json.load(f)
    except:
        return {}
def save(name, data):
    with open(name, "w") as f:
        json.dump(data, f)

stickies = load("sticky.json")
config = load("config.json")
birthdays = load("birthdays.json")

@bot.event
async def on_ready():
    print("Logged in")
    try:
        await bot.tree.sync()
        print("Slash synced")
    except Exception as e:
        print(e)
    bot.loop.create_task(birthday_loop())

async def birthday_loop():
    await bot.wait_until_ready()
    while True:
        try:
            today = datetime.date.today().strftime("%d/%m")
            for uid, bday in list(birthdays.items()):
                if bday == today:
                    for guild in bot.guilds:
                        cid = config.get(str(guild.id), {}).get("birthday_channel")
                        if cid:
                            ch = guild.get_channel(int(cid))
                            if ch:
                                m = guild.get_member(int(uid))
                                name = m.mention if m else f"<@{uid}>"
                                await ch.send(f"Joyeux anniversaire {name} 🎂💜")
                    del birthdays[uid]
                    save("birthdays.json", birthdays)
        except Exception as e:
            print(e)
        await asyncio.sleep(3600)

@bot.event
async def on_member_join(member):
    try:
        role_id = config.get(str(member.guild.id), {}).get("autorole")
        if role_id:
            role = member.guild.get_role(int(role_id))
            if role:
                await member.add_roles(role)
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
            new_msg = await message.channel.send(stickies[cid].get("text", ""))
            stickies[cid]["msg_id"] = new_msg.id
            save("sticky.json", stickies)
        except Exception as e:
            print(e)
    await bot.process_commands(message)

@bot.command()
async def setsticky(ctx, *, text):
    stickies[str(ctx.channel.id)] = {"text": text, "msg_id": None}
    save("sticky.json", stickies)
    msg = await ctx.send(text)
    stickies[str(ctx.channel.id)]["msg_id"] = msg.id
    save("sticky.json", stickies)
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
        save("sticky.json", stickies)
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

@bot.command()
async def setautorole(ctx, role: dc.Role):
    gid = str(ctx.guild.id)
    if gid not in config:
        config[gid] = {}
    config[gid]["autorole"] = str(role.id)
    save("config.json", config)
    await ctx.send(f"Autorole set to {role.mention} !")

@bot.command()
async def setbirthdaychannel(ctx, channel: dc.TextChannel):
    gid = str(ctx.guild.id)
    if gid not in config:
        config[gid] = {}
    config[gid]["birthday_channel"] = str(channel.id)
    save("config.json", config)
    await ctx.send(f"Birthday channel set to {channel.mention} !")

@bot.command()
async def birthday(ctx, date: str):
    birthdays[str(ctx.author.id)] = date
    save("birthdays.json", birthdays)
    await ctx.send(f"Anniversaire enregistre pour le {date} 🎂")

@bot.command()
async def schedule(ctx, duration: str, *, text):
    secs = 60
    try:
        if duration.endswith("s"):
            secs = int(duration[:-1])
        elif duration.endswith("m"):
            secs = int(duration[:-1]) * 60
        elif duration.endswith("h"):
            secs = int(duration[:-1]) * 3600
    except:
        secs = 60
    await ctx.send(f"Message programme dans {duration} !")
    await asyncio.sleep(secs)
    await ctx.send(text)

@bot.command()
async def giveaway(ctx, duration: str, winners: int, *, prize):
    secs = 60
    try:
        if duration.endswith("s"):
            secs = int(duration[:-1])
        elif duration.endswith("m"):
            secs = int(duration[:-1]) * 60
        elif duration.endswith("h"):
            secs = int(duration[:-1]) * 3600
    except:
        secs = 60
    embed = dc.Embed(title="🎉 GIVEAWAY 🎉", description=f"Prix: {prize}\nGagnants: {winners}\nReagis avec 🎉 pour participer !", color=0xA855F7)
    msg = await ctx.send(embed=embed)
    await msg.add_reaction("🎉")
    await asyncio.sleep(secs)
    msg = await ctx.channel.fetch_message(msg.id)
    users = []
    for r in msg.reactions:
        if str(r.emoji) == "🎉":
            async for u in r.users():
                if not u.bot:
                    users.append(u)
    if not users:
        await ctx.send("Personne n'a participe :(")
        return
    random.shuffle(users)
    win = users[:winners]
    await ctx.send(f"Felicitations {' '.join([w.mention for w in win])} ! Vous avez gagne: {prize} 🎉")

@bot.tree.command(name="setsticky", description="Set a sticky message")
async def s_setsticky(interaction: dc.Interaction, text: str):
    stickies[str(interaction.channel.id)] = {"text": text, "msg_id": None}
    save("sticky.json", stickies)
    msg = await interaction.channel.send(text)
    stickies[str(interaction.channel.id)]["msg_id"] = msg.id
    save("sticky.json", stickies)
    await interaction.response.send_message("Sticky set!", ephemeral=True)

@bot.tree.command(name="removesticky", description="Remove sticky")
async def s_removesticky(interaction: dc.Interaction):
    cid = str(interaction.channel.id)
    if cid in stickies:
        del stickies[cid]
        save("sticky.json", stickies)
        await interaction.response.send_message("Sticky removed!", ephemeral=True)
    else:
        await interaction.response.send_message("No stickies set.", ephemeral=True)

@bot.tree.command(name="setautorole", description="Set autorole")
async def s_setautorole(interaction: dc.Interaction, role: dc.Role):
    gid = str(interaction.guild.id)
    if gid not in config:
        config[gid] = {}
    config[gid]["autorole"] = str(role.id)
    save("config.json", config)
    await interaction.response.send_message(f"Autorole set to {role.mention} !", ephemeral=True)

@bot.tree.command(name="giveaway", description="Start a giveaway")
async def s_giveaway(interaction: dc.Interaction, duration: str, winners: int, prize: str):
    await interaction.response.send_message(f"Giveaway lance pour {prize} !", ephemeral=True)
    secs = 60
    try:
        if duration.endswith("s"):
            secs = int(duration[:-1])
        elif duration.endswith("m"):
            secs = int(duration[:-1]) * 60
        elif duration.endswith("h"):
            secs = int(duration[:-1]) * 3600
    except:
        secs = 60
    embed = dc.Embed(title="🎉 GIVEAWAY 🎉", description=f"Prix: {prize}\nGagnants: {winners}\nReagis avec 🎉 !", color=0xA855F7)
    msg = await interaction.channel.send(embed=embed)
    await msg.add_reaction("🎉")
    await asyncio.sleep(secs)
    msg = await interaction.channel.fetch_message(msg.id)
    users = []
    for r in msg.reactions:
        if str(r.emoji) == "🎉":
            async for u in r.users():
                if not u.bot:
                    users.append(u)
    if users:
        random.shuffle(users)
        win = users[:winners]
        await interaction.channel.send(f"Felicitations {' '.join([w.mention for w in win])} ! Vous avez gagne: {prize} 🎉")

@bot.tree.command(name="birthday", description="Save your birthday DD/MM")
async def s_birthday(interaction: dc.Interaction, date: str):
    birthdays[str(interaction.user.id)] = date
    save("birthdays.json", birthdays)
    await interaction.response.send_message(f"Anniversaire enregistre pour le {date} 🎂", ephemeral=True)

@bot.tree.command(name="help", description="Show all commands")
async def s_help(interaction: dc.Interaction):
    txt = "/setsticky - mettre un sticky\n/removesticky - enlever le sticky\n/setautorole - role auto pour les nouveaux\n/giveaway - lancer un giveaway\n/birthday - enregistrer ton anniversaire"
    await interaction.response.send_message(txt, ephemeral=True)

bot.run(os.getenv("TOKEN"))
