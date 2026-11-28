import discord
import discord as dc
import os, json, asyncio, datetime, random, io
from discord.ext import commands, tasks
from discord import app_commands
from flask import Flask
import threading

# PIL en option - si pas installé, le bot marche quand même
try:
    from PIL import Image, ImageDraw, ImageFont
    HAS_PIL = True
except:
    HAS_PIL = False

# --- KEEP ALIVE RENDER ---
app = Flask(__name__)
@app.route('/')
def home():
    return "NiaBot is online!"
def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
threading.Thread(target=run_web, daemon=True).start()

intents = dc.Intents.default()
intents.members = True
intents.message_content = True
intents.reactions = True
bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree

DATA_FILE = "data.json"
def load_data():
    if not os.path.exists(DATA_FILE):
        return {"sticky": {}, "autorole": {}, "birthday_channel": {}, "birthdays": {}, "welcome_channel": {}, "reaction_msg": None}
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except:
        return {"sticky": {}, "autorole": {}, "birthday_channel": {}, "birthdays": {}, "welcome_channel": {}, "reaction_msg": None}
def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)
data = load_data()

COULEURS = {
    "rose": (0xFF9EBB, "🌸"), "violet": (0xB983FF, "💜"), "bleu": (0x8ECFFF, "💙"),
    "menthe": (0x9FF0C0, "🌿"), "peche": (0xFFC59E, "🍑"), "dore": (0xFFD97A, "✨"),
    "holographique": (0xD9B8FF, "🌈"), "aube": (0xFFB8A3, "🌅"), "crepuscule": (0xFF9E7A, "🌇"),
    "bubble": (0xFFA3E0, "🍬"), "ocean": (0x7AD9FF, "🌊"), "nuit": (0x6A7BFF, "🌙")
}
EMOJI_TO_COULEUR = {v[1]: k for k, v in COULEURS.items()}
def mix_hex(c1, c2):
    r = ((c1 >> 16 & 255) + (c2 >> 16 & 255)) // 2
    g = ((c1 >> 8 & 255) + (c2 >> 8 & 255)) // 2
    b = ((c1 & 255) + (c2 & 255)) // 2
    return (r << 16) + (g << 8) + b

def make_welcome_image(name, text, color1, color2):
    if not HAS_PIL:
        return None
    W, H = 900, 300
    img = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        r = int(((color1 >> 16 & 255) * (1-t) + (color2 >> 16 & 255) * t))
        g = int(((color1 >> 8 & 255) * (1-t) + (color2 >> 8 & 255) * t))
        b = int(((color1 & 255) * (1-t) + (color2 & 255) * t))
        draw.line([(0, y), (W, y)], fill=(r, g, b))
    try:
        font_big = ImageFont.truetype("DejaVuSans-Bold.ttf", 55)
        font_small = ImageFont.truetype("DejaVuSans.ttf", 30)
    except:
        font_big = ImageFont.load_default()
        font_small = ImageFont.load_default()
    draw.text((50, 70), text, fill="white", font=font_big)
    draw.text((50, 160), name, fill="white", font=font_small)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf

@bot.event
async def on_ready():
    print(f"{bot.user} connecté !")
    try:
        await tree.sync()
    except Exception as e:
        print(e)
    check_birthdays.start()

# --- STICKY AVEC IMAGE ---
@tree.command(name="setsticky", description="Sticky avec texte + image en option")
@app_commands.describe(texte="Le texte du sticky", image="Image en option")
async def setsticky(inter: dc.Interaction, texte: str, image: dc.Attachment = None):
    data["sticky"][str(inter.channel.id)] = {"texte": texte, "image": image.url if image else None}
    save_data()
    await inter.response.send_message(f"✅ Sticky mis : {texte}", ephemeral=True)

@tree.command(name="removesticky", description="Enlever le sticky")
async def removesticky(inter: dc.Interaction):
    data["sticky"].pop(str(inter.channel.id), None)
    save_data()
    await inter.response.send_message("✅ Sticky enlevé", ephemeral=True)

@tree.command(name="liststicky", description="Voir les stickys")
async def liststicky(inter: dc.Interaction):
    txt = "\n".join([f"<#{k}> : {v.get('texte','') if isinstance(v, dict) else v}" for k, v in data["sticky"].items()]) or "Aucun sticky"
    await inter.response.send_message(txt, ephemeral=True)

@bot.event
async def on_message(msg):
    if msg.author.bot:
        return
    await bot.process_commands(msg)
    sid = str(msg.channel.id)
    if sid in data["sticky"]:
        s = data["sticky"][sid]
        if isinstance(s, str):
            s = {"texte": s, "image": None}
        async for m in msg.channel.history(limit=20):
            if m.author == bot.user and s["texte"] in m.content:
                try: await m.delete()
                except: pass
                break
        if s.get("image"):
            await msg.channel.send(s["texte"])
            await msg.channel.send(s["image"])
        else:
            await msg.channel.send(s["texte"])

# --- AUTOROLE + BIENVENUE ---
@tree.command(name="setautorole", description="Rôle auto pour les nouveaux")
async def setautorole(inter: dc.Interaction, role: dc.Role):
    data["autorole"][str(inter.guild.id)] = role.id
    save_data()
    await inter.response.send_message(f"✅ Autorole : {role.name}", ephemeral=True)

@tree.command(name="setwelcome", description="Salon bienvenue / au revoir")
async def setwelcome(inter: dc.Interaction, salon: dc.TextChannel):
    data["welcome_channel"][str(inter.guild.id)] = str(salon.id)
    save_data()
    await inter.response.send_message(f"✅ Salon bienvenue : {salon.mention}", ephemeral=True)

@bot.event
async def on_member_join(member):
    rid = data["autorole"].get(str(member.guild.id))
    if rid:
        role = member.guild.get_role(rid)
        if role:
            try: await member.add_roles(role)
            except: pass
    cid = data["welcome_channel"].get(str(member.guild.id))
    ch = member.guild.get_channel(int(cid)) if cid else member.guild.system_channel
    if ch:
        img = make_welcome_image(member.display_name, "BIENVENUE !", 0xFF9EBB, 0xB983FF)
        if img:
            await ch.send(f"Bienvenue {member.mention} 💜", file=dc.File(img, filename="bienvenue.png"))
        else:
            await ch.send(f"Bienvenue {member.mention} 💜🎉")

@bot.event
async def on_member_remove(member):
    cid = data["welcome_channel"].get(str(member.guild.id))
    ch = member.guild.get_channel(int(cid)) if cid else member.guild.system_channel
    if ch:
        img = make_welcome_image(member.display_name, "AU REVOIR...", 0x6A7BFF, 0x2B2B4A)
        if img:
            await ch.send(f"Au revoir {member.display_name} 💜", file=dc.File(img, filename="aurevoir.png"))
        else:
            await ch.send(f"Au revoir {member.display_name} 💜")

# --- COULEURS + MIX + REACTIONS #ROLES ---
async def give_color_role(member, guild, couleur):
    couleur = couleur.lower()
    if couleur not in COULEURS:
        return False
    for r in list(member.roles):
        if r.name.startswith("Couleur-") or r.name.startswith("Mix-"):
            try: await member.remove_roles(r)
            except: pass
    nom = f"Couleur-{couleur.capitalize()}"
    role = dc.utils.get(guild.roles, name=nom)
    if not role:
        role = await guild.create_role(name=nom, colour=dc.Colour(COULEURS[couleur][0]))
    await member.add_roles(role)
    return True

@tree.command(name="couleur", description="Choisir une couleur pour ton pseudo")
async def couleur(inter: dc.Interaction, couleur: str):
    ok = await give_color_role(inter.user, inter.guild, couleur)
    if ok:
        await inter.response.send_message(f"✅ Ta couleur : {couleur} 💜", ephemeral=True)
    else:
        await inter.response.send_message(f"Couleurs : {', '.join(COULEURS.keys())}", ephemeral=True)

@tree.command(name="mix", description="Mélanger 2 couleurs")
async def mix(inter: dc.Interaction, c1: str, c2: str):
    c1, c2 = c1.lower(), c2.lower()
    if c1 not in COULEURS or c2 not in COULEURS:
        await inter.response.send_message(f"Couleurs : {', '.join(COULEURS.keys())}", ephemeral=True)
        return
    nouvelle = mix_hex(COULEURS[c1][0], COULEURS[c2][0])
    for r in list(inter.user.roles):
        if r.name.startswith("Couleur-") or r.name.startswith("Mix-"):
            try: await inter.user.remove_roles(r)
            except: pass
    nom = f"Mix-{c1.capitalize()}-{c2.capitalize()}"
    role = dc.utils.get(inter.guild.roles, name=nom)
    if not role:
        role = await inter.guild.create_role(name=nom, colour=dc.Colour(nouvelle))
    await inter.user.add_roles(role)
    await inter.response.send_message(f"✅ Ton mix : {c1} + {c2} = {nom} 🎨", ephemeral=True)

@tree.command(name="setupcouleurs", description="Créer le message COULEUR avec réactions dans #Rôles")
async def setupcouleurs(inter: dc.Interaction, salon: dc.TextChannel):
    lignes = "\n".join([f"{emoji} {nom.capitalize()}" for nom, (col, emoji) in COULEURS.items()])
    embed = dc.Embed(title="🍭 COULEUR 🍭", description=f"Choisis ta couleur pour personnaliser ton nom\n\n{lignes}\n\nClique sur une réaction pour recevoir la couleur !", color=0xFF9EBB)
    msg = await salon.send(embed=embed)
    for _, emoji in COULEURS.values():
        await msg.add_reaction(emoji)
    data["reaction_msg"] = str(msg.id)
    save_data()
    await inter.response.send_message(f"✅ Message COULEUR créé dans {salon.mention}", ephemeral=True)

@bot.event
async def on_raw_reaction_add(payload):
    if payload.user_id == bot.user.id:
        return
    if str(payload.message_id) != str(data.get("reaction_msg")):
        return
    guild = bot.get_guild(payload.guild_id)
    member = guild.get_member(payload.user_id)
    if not member:
        return
    couleur = EMOJI_TO_COULEUR.get(str(payload.emoji))
    if couleur:
        await give_color_role(member, guild, couleur)

@bot.event
async def on_raw_reaction_remove(payload):
    if str(payload.message_id) != str(data.get("reaction_msg")):
        return
    guild = bot.get_guild(payload.guild_id)
    member = guild.get_member(payload.user_id)
    if not member:
        return
    couleur = EMOJI_TO_COULEUR.get(str(payload.emoji))
    if couleur:
        role = dc.utils.get(guild.roles, name=f"Couleur-{couleur.capitalize()}")
        if role and role in member.roles:
            try: await member.remove_roles(role)
            except: pass

# --- GIVEAWAY AVEC @everyone AU DEBUT + TEMPS ---
@tree.command(name="giveaway", description="Giveaway avec temps")
@app_commands.describe(duree="Ex: 10m, 1h, 1d", prix="Le prix", gagnants="Nombre de gagnants")
async def giveaway(inter: dc.Interaction, duree: str, prix: str, gagnants: int = 1):
    await inter.response.send_message("🎉 Giveaway lancé !", ephemeral=True)
    mult = {"m": 60, "h": 3600, "d": 86400}
    try:
        val = int(duree[:-1]); unit = duree[-1].lower()
        secondes = val * mult.get(unit, 60)
    except:
        secondes = 3600
    embed = dc.Embed(title="🎉 GIVEAWAY 🎉", description=f"Prix : **{prix}**\nGagnants : **{gagnants}**\nSe termine dans **{duree}**\nRéagis avec 🎉 !", color=0xFF9EBB)
    await inter.channel.send(f"@everyone 🎉 Nouveau giveaway ! Prix : **{prix}** - Se termine dans **{duree}** !")
    msg = await inter.channel.send(embed=embed)
    await msg.add_reaction("🎉")
    await asyncio.sleep(secondes)
    msg = await inter.channel.fetch_message(msg.id)
    users = [u async for u in msg.reactions[0].users() if not u.bot]
    if not users:
        await inter.channel.send("Personne n'a participé 😭")
        return
    wins = random.sample(users, min(gagnants, len(users)))
    await inter.channel.send(f"@everyone 🎉 Félicitations {', '.join([w.mention for w in wins])} tu as gagné **{prix}** ! 🎉")

# --- ANNIVERSAIRES AVEC @everyone ---
@tree.command(name="setbirthdaychannel", description="Salon des anniversaires")
async def setbirthdaychannel(inter: dc.Interaction, salon: dc.TextChannel):
    data["birthday_channel"][str(inter.guild.id)] = str(salon.id)
    save_data()
    await inter.response.send_message(f"✅ Salon anniversaire : {salon.mention}", ephemeral=True)

@tree.command(name="birthday", description="Ton anniversaire JJ/MM")
async def birthday(inter: dc.Interaction, date: str):
    data["birthdays"][f"{inter.guild.id}-{inter.user.id}"] = date
    save_data()
    await inter.response.send_message(f"✅ Ton anniversaire : {date} 🎂", ephemeral=True)

@tasks.loop(hours=1)
async def check_birthdays():
    today = datetime.datetime.now().strftime("%d/%m")
    for key, date in list(data["birthdays"].items()):
        if date == today:
            gid, uid = key.split("-")
            ch_id = data["birthday_channel"].get(gid)
            if not ch_id: continue
            ch = bot.get_channel(int(ch_id))
            if ch:
                guild = bot.get_guild(int(gid))
                member = guild.get_member(int(uid)) if guild else None
                mention = member.mention if member else f"<@{uid}>"
                await ch.send(f"@everyone 🎂 Joyeux anniversaire {mention} 🎂💜\nToute l'équipe te souhaite un super anniversaire !")

# --- SCHEDULE ---
@tree.command(name="schedule", description="Message programmé dans X minutes")
async def schedule(inter: dc.Interaction, minutes: int, texte: str):
    await inter.response.send_message(f"✅ Message programmé dans {minutes} min", ephemeral=True)
    await asyncio.sleep(minutes * 60)
    await inter.channel.send(texte)

@tree.command(name="help", description="Voir toutes les commandes")
async def help_cmd(inter: dc.Interaction):
    txt = """**NiaBot 💜**
/setsticky texte + image - sticky avec image
/removesticky - enlever sticky
/setautorole - rôle auto
/setwelcome - salon bienvenue
/couleur - couleur pseudo
/mix - mélanger 2 couleurs
/setupcouleurs - message COULEUR avec réactions
/giveaway - giveaway avec temps + @everyone
/birthday - ton anniversaire
/setbirthdaychannel - salon anniversaire
/schedule - message programmé
/help - aide"""
    await inter.response.send_message(txt, ephemeral=True)
    # ---------- GIVEAWAY END + REROLL ----------
import asyncio

@bot.tree.command(name="giveaway_end", description="Terminer un giveaway tout de suite")
@discord.app_commands.describe(message_id="L'ID du message du giveaway")
async def giveaway_end(interaction: discord.Interaction, message_id: str):
    try:
        msg_id = int(message_id)
    except:
        await interaction.response.send_message("❌ Mets juste le chiffre de l'ID du message.", ephemeral=True)
        return
    await interaction.response.send_message("⏳ Je finis le giveaway...", ephemeral=True)
    try:
        msg = await interaction.channel.fetch_message(msg_id)
    except:
        await interaction.followup.send("❌ Je trouve pas ce message dans ce salon.", ephemeral=True)
        return
    # On recupere les gens qui ont reagi 🎉
    users = []
    for react in msg.reactions:
        if str(react.emoji) == "🎉":
            async for u in react.users():
                if not u.bot:
                    users.append(u)
    if not users:
        await interaction.followup.send("❌ Personne n'a reagi 🎉, pas de gagnant.", ephemeral=True)
        return
    # On essaie de retrouver le nombre de gagnants dans le message
    gagnants_nb = 1
    if "Gagnants" in msg.content:
        try:
            # Ex : Gagnants : 2
            import re
            m = re.search(r"Gagnants.*?(\d+)", msg.content)
            if m:
                gagnants_nb = int(m.group(1))
        except:
            gagnants_nb = 1
    import random as _random
    gagnants = _random.sample(users, min(gagnants_nb, len(users)))
    mentions = " ".join([g.mention for g in gagnants])
    await interaction.channel.send(f"🎉 **Giveaway termine !**\n@everyone Felicitations {mentions} ! Vous avez gagne ! 🎉💜")

@bot.tree.command(name="giveaway_reroll", description="Retirer un nouveau gagnant")
@discord.app_commands.describe(message_id="L'ID du message du giveaway")
async def giveaway_reroll(interaction: discord.Interaction, message_id: str):
    try:
        msg_id = int(message_id)
    except:
        await interaction.response.send_message("❌ Mets juste le chiffre de l'ID.", ephemeral=True)
        return
    await interaction.response.send_message("⏳ Je retire un nouveau gagnant...", ephemeral=True)
    try:
        msg = await interaction.channel.fetch_message(msg_id)
    except:
        await interaction.followup.send("❌ Je trouve pas ce message.", ephemeral=True)
        return
    users = []
    for react in msg.reactions:
        if str(react.emoji) == "🎉":
            async for u in react.users():
                if not u.bot:
                    users.append(u)
    if not users:
        await interaction.followup.send("❌ Personne n'a reagi.", ephemeral=True)
        return
    import random as _random
    gagnant = _random.choice(users)
    await interaction.channel.send(f"🎉 **Nouveau tirage !**\n@everyone Felicitations {gagnant.mention} ! Tu as gagne ! 🎉💜")

TOKEN = os.environ.get("DISCORD_TOKEN") or os.environ.get("TOKEN")
bot.run(TOKEN)
