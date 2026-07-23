"""
Squad Discord Bot - Single file verzija
Igre: Kaladont, Brojanje, Pecanje, Brak, Slots
"""

import os
import json
import random
import time
import asyncio
import datetime
import discord
from discord import app_commands
from discord.ext import commands

# ═══════════════════════════════════════════════════════════════════════════════
#  STORE — čuvanje podataka u data.json
# ═══════════════════════════════════════════════════════════════════════════════

DATA_FILE = "data.json"

_store: dict = {
    "economy": {},
    "marriages": {},
    "kaladont_games": {},
    "brojanje_channels": {},
    "fishing_cooldowns": {},
    "fish_inventory": {},
}


def _load() -> None:
    global _store
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            _store = {**_store, **loaded}
        except Exception:
            pass


def _save() -> None:
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(_store, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def get_balance(uid: str) -> int:
    return _store["economy"].get(uid, 1000)


def set_balance(uid: str, amt: int) -> None:
    _store["economy"][uid] = max(0, int(amt))
    _save()


def add_balance(uid: str, amt: int) -> None:
    set_balance(uid, get_balance(uid) + amt)


def remove_balance(uid: str, amt: int) -> bool:
    b = get_balance(uid)
    if b < amt:
        return False
    set_balance(uid, b - amt)
    return True


def get_kaladont(cid: str):
    return _store["kaladont_games"].get(cid)


def set_kaladont(cid: str, game: dict) -> None:
    _store["kaladont_games"][cid] = game
    _save()


def del_kaladont(cid: str):
    g = _store["kaladont_games"].pop(cid, None)
    _save()
    return g


def get_brojanje(cid: str) -> dict:
    return _store["brojanje_channels"].get(cid, {"enabled": False, "count": 0, "last_uid": None})


def set_brojanje(cid: str, state: dict) -> None:
    _store["brojanje_channels"][cid] = state
    _save()


def get_marriage(uid: str):
    return _store["marriages"].get(uid)


def set_marriage(uid1: str, uid2: str, since: float) -> None:
    _store["marriages"][uid1] = {"partner_id": uid2, "since": since}
    _store["marriages"][uid2] = {"partner_id": uid1, "since": since}
    _save()


def del_marriage(uid: str) -> None:
    m = _store["marriages"].pop(uid, None)
    if m:
        _store["marriages"].pop(m["partner_id"], None)
    _save()


def get_fc(uid: str) -> float:
    return _store["fishing_cooldowns"].get(uid, 0)


def set_fc(uid: str, ts: float) -> None:
    _store["fishing_cooldowns"][uid] = ts
    _save()


def get_inv(uid: str) -> list:
    return _store["fish_inventory"].get(uid, [])


def add_inv(uid: str, fish: dict) -> None:
    inv = get_inv(uid)
    for f in inv:
        if f["name"] == fish["name"]:
            f["count"] += 1
            _store["fish_inventory"][uid] = inv
            _save()
            return
    inv.append({**fish, "count": 1})
    _store["fish_inventory"][uid] = inv
    _save()


# ═══════════════════════════════════════════════════════════════════════════════
#  KALADONT
# ═══════════════════════════════════════════════════════════════════════════════

PENGUIN = "https://i.imgur.com/6WJ7aQP.png"


def k_required(word: str) -> str:
    return word[-2:].upper()


def k_active_embed(last_word: str, player_name: str, chain: int) -> discord.Embed:
    nxt = k_required(last_word)
    e = discord.Embed(
        title="🎮✨  KALADONT",
        description="🔥🔥🔥🔥  **aktivna igra**  🔥🔥🔥🔥",
        color=0x9B59B6,
    )
    e.set_thumbnail(url=PENGUIN)
    e.add_field(name="⚡ Zadnja riječ", value=f"`{last_word.upper()}`", inline=True)
    e.add_field(name="🔊 Odigrao/la", value=player_name, inline=True)
    e.add_field(name="🔥 Niz", value=f"**#{chain}**", inline=True)
    e.add_field(name="▶ Sljedeća počinje sa", value=f"## {nxt}", inline=False)
    e.set_footer(text="🎯 Pritisni dugme za kraj igre")
    return e


def k_word_embed(word: str, player_name: str, chain: int) -> discord.Embed:
    nxt = k_required(word)
    e = discord.Embed(
        description=f"⚡ **{word.upper()}** • 🔊 {player_name} • 🔥 **#{chain}**",
        color=0x9B59B6,
    )
    e.add_field(name="▶ Sljedeća", value=f"`{nxt}`", inline=False)
    e.set_footer(text="SQUAD Kaladont")
    return e


def k_end_embed(cid: str) -> discord.Embed:
    game = del_kaladont(str(cid))
    desc = (
        f"Igra završena! Niz: **#{game['chain']}** | Zadnja: `{game['last_word']}`"
        if game else "Igra je završena!"
    )
    return discord.Embed(title="🎮 KALADONT — Igra završena!", description=desc, color=0xE74C3C)


class KaladontView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="⚠ Pomoć", style=discord.ButtonStyle.secondary, custom_id="k_help")
    async def help_btn(self, inter: discord.Interaction, _btn):
        e = discord.Embed(
            title="🎮 Kaladont — Pomoć",
            description=(
                "**Kaladont** je igra lanca riječi!\n\n"
                "**Pravila:**\n"
                "• Svaka nova riječ mora počinjati sa **zadnja 2 slova** prethodne\n"
                "• Isti igrač ne može igrati dva puta zaredom\n"
                "• Svaka ispravna riječ donosi **10 🔥**\n\n"
                "**Primjer:** LJETO → **TO**POLA → **LA**ĐICA → ..."
            ),
            color=0x9B59B6,
        )
        await inter.response.send_message(embed=e, ephemeral=True)

    @discord.ui.button(label="🔴 Završi igru", style=discord.ButtonStyle.danger, custom_id="k_end")
    async def end_btn(self, inter: discord.Interaction, _btn):
        e = k_end_embed(inter.channel_id)
        await inter.response.edit_message(embed=e, view=None)


async def kaladont_on_message(message: discord.Message) -> None:
    if message.author.bot or not message.guild:
        return
    cid = str(message.channel.id)
    game = get_kaladont(cid)
    if not game:
        return
    text = message.content.strip()
    clean = (text.lower()
             .replace("č", "c").replace("ć", "c").replace("š", "s")
             .replace("đ", "d").replace("ž", "z"))
    if not clean.isalpha() or len(text) < 2:
        return
    word = text.upper()
    req = k_required(game["last_word"])
    if not word.startswith(req):
        await message.add_reaction("❌")
        return
    if message.author.id == game["last_uid"]:
        await message.add_reaction("⛔")
        return
    chain = game["chain"] + 1
    set_kaladont(cid, {"last_word": word, "last_uid": message.author.id, "chain": chain})
    add_balance(str(message.author.id), 10)
    await message.add_reaction("✅")
    await message.channel.send(embed=k_word_embed(word, message.author.display_name, chain))


# ═══════════════════════════════════════════════════════════════════════════════
#  BROJANJE
# ═══════════════════════════════════════════════════════════════════════════════

async def brojanje_on_message(message: discord.Message) -> None:
    if message.author.bot or not message.guild:
        return
    cid = str(message.channel.id)
    state = get_brojanje(cid)
    if not state["enabled"]:
        return
    text = message.content.strip()
    try:
        num = int(text)
        if str(num) != text:
            return
    except ValueError:
        return
    expected = state["count"] + 1
    if num != expected:
        await message.add_reaction("❌")
        set_brojanje(cid, {"enabled": True, "count": 0, "last_uid": None})
        e = discord.Embed(
            description=(
                f"❌ **{message.author.display_name}** je pogriješio/la! "
                f"Trebao: **{expected}**, rekao: **{num}**.\nBrojanje resetovano na **0**!"
            ),
            color=0xE74C3C,
        )
        await message.channel.send(embed=e)
        return
    if str(message.author.id) == state.get("last_uid"):
        await message.add_reaction("⛔")
        return
    set_brojanje(cid, {"enabled": True, "count": num, "last_uid": str(message.author.id)})
    await message.add_reaction("✅")
    e = discord.Embed(
        description=f"✅ **#{num}** · sljedeći: **{num + 1}**\nBrojao/la: {message.author.display_name}",
        color=0x2ECC71,
    )
    await message.channel.send(embed=e)


# ═══════════════════════════════════════════════════════════════════════════════
#  PECANJE
# ═══════════════════════════════════════════════════════════════════════════════

FISH_TABLE = [
    {"emoji": "🥾", "name": "Stara cipela",   "value": 5,    "chance": 0.10, "rarity": "Smeće",        "color": 0x7F8C8D},
    {"emoji": "🗑️",  "name": "Kanta smeća",   "value": 3,    "chance": 0.08, "rarity": "Smeće",        "color": 0x7F8C8D},
    {"emoji": "🐟",  "name": "Skuša",          "value": 50,   "chance": 0.25, "rarity": "Obična",       "color": 0x3498DB},
    {"emoji": "🐠",  "name": "Tropska riba",   "value": 100,  "chance": 0.18, "rarity": "Neobična",     "color": 0xE67E22},
    {"emoji": "🐡",  "name": "Riba balon",     "value": 75,   "chance": 0.14, "rarity": "Neobična",     "color": 0xF39C12},
    {"emoji": "🦀",  "name": "Rak",            "value": 120,  "chance": 0.09, "rarity": "Rijetka",      "color": 0xE74C3C},
    {"emoji": "🦑",  "name": "Lignja",         "value": 150,  "chance": 0.06, "rarity": "Rijetka",      "color": 0x8E44AD},
    {"emoji": "🐙",  "name": "Hobotnica",      "value": 200,  "chance": 0.04, "rarity": "Epska",        "color": 0x9B59B6},
    {"emoji": "🦞",  "name": "Jastog",         "value": 300,  "chance": 0.015,"rarity": "Epska",        "color": 0xC0392B},
    {"emoji": "🦈",  "name": "Morski pas",     "value": 500,  "chance": 0.008,"rarity": "Legendarna",   "color": 0x2C3E50},
    {"emoji": "💰",  "name": "Vreća novca",    "value": 1000, "chance": 0.002,"rarity": "ULTRA RIJETKA","color": 0xF1C40F},
]
FISHING_CD = 30


def _catch_fish() -> dict:
    r = random.random()
    c = 0.0
    for f in FISH_TABLE:
        c += f["chance"]
        if r < c:
            return f
    return FISH_TABLE[2]


def fishing_cooldown_left(uid: str) -> float:
    return max(0.0, FISHING_CD - (time.time() - get_fc(uid)))


def do_fish(uid: str) -> dict:
    cd = fishing_cooldown_left(uid)
    if cd > 0:
        return {"cooldown": cd}
    caught = _catch_fish()
    set_fc(uid, time.time())
    add_balance(uid, caught["value"])
    add_inv(uid, {"emoji": caught["emoji"], "name": caught["name"], "value": caught["value"]})
    return {"caught": caught, "balance": get_balance(uid)}


def fish_result_embed(name: str, result: dict) -> discord.Embed:
    if "cooldown" in result:
        e = discord.Embed(
            title="🎣 Pecanje",
            description=f"⏳ Čekaj još **{int(result['cooldown'])+1}s** prije sljedećeg bacanja!",
            color=0xE74C3C,
        )
        e.set_footer(text=f"Pecač: {name}")
        return e
    caught = result["caught"]
    val = caught["value"]
    if val >= 1000:
        desc = f"🎉 **NEVJEROVATNO!** Uhvatio/la si {caught['emoji']} **{caught['name']}**!\n\n💰 Zarađeno: **+{val} 🔥**"
    elif val <= 10:
        desc = f"Uhvatio/la si {caught['emoji']} **{caught['name']}**... Bar nešto 😅\n\n💰 Prodato za: **+{val} 🔥**"
    else:
        desc = f"Uhvatio/la si {caught['emoji']} **{caught['name']}**!\n\n💰 Zarađeno: **+{val} 🔥**"
    e = discord.Embed(title="🎣 Pecanje", description=desc, color=caught["color"])
    e.add_field(name="🏷️ Rijedkost", value=caught["rarity"], inline=True)
    e.add_field(name="💎 Vrijednost", value=f"{val} 🔥", inline=True)
    e.add_field(name="🔥 Balans", value=f"{result['balance']:,} 🔥", inline=True)
    e.set_footer(text=f"Pecač: {name} • Hlađenje: {FISHING_CD}s")
    return e


def inv_embed(uid: str, name: str) -> discord.Embed:
    inv = get_inv(uid)
    bal = get_balance(uid)
    if not inv:
        e = discord.Embed(
            title="🎣 Ribolovni inventar",
            description="Nemaš ništa! Idi pecati! `/pecaj`",
            color=0x3498DB,
        )
        e.set_footer(text=f"Pecač: {name}")
        return e
    lines = [f"{f['emoji']} **{f['name']}** ×{f['count']} — {f['value']*f['count']} 🔥"
             for f in sorted(inv, key=lambda x: -x["value"])]
    e = discord.Embed(title="🎣 Ribolovni inventar", description="\n".join(lines), color=0x3498DB)
    e.add_field(name="🔥 Ukupni balans", value=f"{bal:,} 🔥")
    e.set_footer(text=f"Pecač: {name}")
    return e


# ═══════════════════════════════════════════════════════════════════════════════
#  SLOTS
# ═══════════════════════════════════════════════════════════════════════════════

SLOT_SYMS = ["💎", "7️⃣", "🍒", "🍋", "🔔", "⭐", "🍀"]
SLOT_WEIGHTS = [2, 5, 15, 20, 20, 20, 18]


def _slot_spin() -> tuple:
    return tuple(random.choices(SLOT_SYMS, weights=SLOT_WEIGHTS, k=3))


def _slot_mult(s1, s2, s3) -> float:
    if s1 == s2 == s3:
        if s1 == "💎": return 10
        if s1 == "7️⃣": return 7
        if s1 == "🍒": return 4
        return 3
    if s1 == s2 or s2 == s3 or s1 == s3:
        return 1.5
    return 0


def play_slots(uid: str, bet: int) -> dict:
    bal = get_balance(uid)
    if bet <= 0: return {"error": "Ulog mora biti veći od 0!"}
    if bet > bal: return {"error": f"Nemaš dovoljno 🔥! Balans: **{bal:,} 🔥**"}
    if bet > 1_000_000: return {"error": "Maksimalni ulog je **1.000.000 🔥**!"}
    remove_balance(uid, bet)
    s1, s2, s3 = _slot_spin()
    mult = _slot_mult(s1, s2, s3)
    payout = int(bet * mult)
    if payout > 0:
        add_balance(uid, payout)
    return {"symbols": (s1, s2, s3), "multiplier": mult, "payout": payout,
            "net": payout - bet, "balance": get_balance(uid), "won": payout >= bet}


def slots_spin_embed(name: str, av: str | None, bet: int, bal: int) -> discord.Embed:
    e = discord.Embed(title="🎰  SLOTS", description="[ 🔄 ] [ 🔄 ] [ 🔄 ]", color=0x7F8C8D)
    e.set_author(name=name, icon_url=av)
    e.add_field(name="\u200b", value=f"🟡 | Ulog: **{bet:,}** • 🔥 | Balans: **{bal:,}**", inline=False)
    e.set_footer(text="Vrte se...")
    return e


def slots_result_embed(name: str, av: str | None, bet: int, res: dict) -> discord.Embed:
    s1, s2, s3 = res["symbols"]
    mult = res["multiplier"]
    if mult >= 10:   color, footer = 0xF1C40F, "🎉 JACKPOT!!!"
    elif mult >= 7:  color, footer = 0xF39C12, "🔥 VELIKA POBJEDA!"
    elif mult >= 3:  color, footer = 0x2ECC71, f"✅ Pobijedio/la! (×{mult:.0f})"
    elif mult > 0:   color, footer = 0x27AE60, "✅ Par!"
    else:            color, footer = 0xE74C3C, "❌ Gubitak..."
    e = discord.Embed(title="🎰  SLOTS", description=f"[ {s1} ] [ {s2} ] [ {s3} ]", color=color)
    e.set_author(name=name, icon_url=av)
    e.add_field(name="\u200b", value=f"🟡 | Ulog: **{bet:,}** • 🔥 | Balans: **{res['balance']:,}**", inline=False)
    e.set_footer(text=footer)
    return e


# ═══════════════════════════════════════════════════════════════════════════════
#  BRAK
# ═══════════════════════════════════════════════════════════════════════════════

class ProposalView(discord.ui.View):
    def __init__(self, from_id: int, to_id: int):
        super().__init__(timeout=60)
        self.from_id = from_id
        self.to_id = to_id

    @discord.ui.button(label="💒 Prihvatam!", style=discord.ButtonStyle.success)
    async def accept(self, inter: discord.Interaction, _btn):
        if inter.user.id != self.to_id:
            await inter.response.send_message("Ovaj prijedlog nije za tebe!", ephemeral=True)
            return
        set_marriage(str(self.from_id), str(self.to_id), time.time())
        try:
            from_user = await inter.client.fetch_user(self.from_id)
            fu = from_user.mention
        except Exception:
            fu = f"<@{self.from_id}>"
        e = discord.Embed(
            title="💒 Vjenčanje!",
            description=f"🎊 Čestitamo! {fu} i {inter.user.mention} su sada **u braku**! 💕\nNeka vam je sretno! 🥂",
            color=0xFF69B4,
        )
        self.stop()
        await inter.response.edit_message(embed=e, view=None)

    @discord.ui.button(label="💔 Odbijam", style=discord.ButtonStyle.danger)
    async def decline(self, inter: discord.Interaction, _btn):
        if inter.user.id != self.to_id:
            await inter.response.send_message("Ovaj prijedlog nije za tebe!", ephemeral=True)
            return
        e = discord.Embed(description=f"💔 {inter.user.mention} je odbio/la prijedlog.", color=0xE74C3C)
        self.stop()
        await inter.response.edit_message(embed=e, view=None)


def marriage_status_embed(user: discord.User, partner, since: float) -> discord.Embed:
    if not partner:
        return discord.Embed(
            title="💍 Bračni status",
            description=f"{user.mention} nije u braku. Koristi `/udaj-se @korisnik`! 💕",
            color=0x95A5A6,
        )
    since_dt = datetime.datetime.fromtimestamp(since)
    days = (datetime.datetime.now() - since_dt).days
    e = discord.Embed(title="💍 Bračni status", color=0xFF69B4)
    e.add_field(name="❤️ U braku sa", value=partner.mention if hasattr(partner, "mention") else str(partner), inline=True)
    e.add_field(name="📅 Od", value=since_dt.strftime("%d.%m.%Y"), inline=True)
    e.add_field(name="⏳ Trajanje", value=f"{days} dana", inline=True)
    return e


# ═══════════════════════════════════════════════════════════════════════════════
#  BOT SETUP
# ═══════════════════════════════════════════════════════════════════════════════

intents = discord.Intents.default()
intents.message_content = True
intents.messages = True

bot = commands.Bot(command_prefix="!", intents=intents)
_load()


@bot.event
async def on_ready():
    print(f"✅ Bot pokrenut kao {bot.user} ({bot.user.id})")
    bot.add_view(KaladontView())  # re-register persistent view
    try:
        synced = await bot.tree.sync()
        print(f"✅ Synced {len(synced)} slash komandi")
    except Exception as e:
        print(f"❌ Greška pri sync: {e}")


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return
    await asyncio.gather(
        kaladont_on_message(message),
        brojanje_on_message(message),
    )
    await bot.process_commands(message)


# ─── KALADONT commands ────────────────────────────────────────────────────────

kaladont_grp = app_commands.Group(name="kaladont", description="🎮 Kaladont — igra lanca riječi")


@kaladont_grp.command(name="start", description="Pokreni kaladont igru")
@app_commands.describe(rijec="Početna riječ")
async def kaladont_start(inter: discord.Interaction, rijec: str):
    cid = str(inter.channel_id)
    if get_kaladont(cid):
        await inter.response.send_message(
            embed=discord.Embed(description="❌ Kaladont je već aktivan! Završi ga prvo.", color=0xE74C3C),
            ephemeral=True,
        )
        return
    rijec = rijec.strip()
    if len(rijec) < 2:
        await inter.response.send_message("Riječ mora imati najmanje 2 slova!", ephemeral=True)
        return
    word = rijec.upper()
    set_kaladont(cid, {"last_word": word, "last_uid": inter.user.id, "chain": 1})
    view = KaladontView()
    await inter.response.send_message(embed=k_active_embed(word, inter.user.display_name, 1), view=view)


@kaladont_grp.command(name="stop", description="Završi aktivnu kaladont igru")
async def kaladont_stop(inter: discord.Interaction):
    await inter.response.send_message(embed=k_end_embed(inter.channel_id))


bot.tree.add_command(kaladont_grp)


# ─── BROJANJE commands ────────────────────────────────────────────────────────

brojanje_grp = app_commands.Group(name="brojanje", description="🔢 Sistem brojanja")


@brojanje_grp.command(name="enable", description="Uključi brojanje u kanalu")
async def br_enable(inter: discord.Interaction):
    s = get_brojanje(str(inter.channel_id))
    s["enabled"] = True
    set_brojanje(str(inter.channel_id), s)
    e = discord.Embed(
        title="🔢 Brojanje uključeno!",
        description="Aktivno u ovom kanalu. Počnite od **1**!\n• Isti korisnik ne može pisati dva puta zaredom\n• Pogrešan broj resetuje na 0!",
        color=0x2ECC71,
    )
    await inter.response.send_message(embed=e)


@brojanje_grp.command(name="disable", description="Isključi brojanje u kanalu")
async def br_disable(inter: discord.Interaction):
    s = get_brojanje(str(inter.channel_id))
    s["enabled"] = False
    set_brojanje(str(inter.channel_id), s)
    await inter.response.send_message(embed=discord.Embed(title="🔢 Brojanje isključeno", color=0xE74C3C))


@brojanje_grp.command(name="reset", description="Resetuj brojanje na 0")
async def br_reset(inter: discord.Interaction):
    set_brojanje(str(inter.channel_id), {"enabled": True, "count": 0, "last_uid": None})
    await inter.response.send_message(
        embed=discord.Embed(title="🔢 Resetovano!", description="Počnite od **1**!", color=0xF39C12)
    )


@brojanje_grp.command(name="status", description="Status brojanja")
async def br_status(inter: discord.Interaction):
    s = get_brojanje(str(inter.channel_id))
    e = discord.Embed(title="🔢 Status brojanja", color=0x3498DB)
    e.add_field(name="Status", value="✅ Aktivno" if s["enabled"] else "❌ Neaktivno", inline=True)
    e.add_field(name="Trenutni", value=f"**{s['count']}**", inline=True)
    e.add_field(name="Sljedeći", value=f"**{s['count']+1}**", inline=True)
    await inter.response.send_message(embed=e)


bot.tree.add_command(brojanje_grp)


# ─── PECANJE commands ──────────────────────────────────────────────────────────

@bot.tree.command(name="pecaj", description="🎣 Baci udicu i uhvati ribu!")
async def cmd_pecaj(inter: discord.Interaction):
    await inter.response.defer()
    await inter.followup.send(
        embed=discord.Embed(title="🎣 Pecanje", description="🎣 Bacio/la si štap... Čekaj...", color=0x3498DB)
    )
    await asyncio.sleep(2)
    result = do_fish(str(inter.user.id))
    embed = fish_result_embed(inter.user.display_name, result)
    msg = await inter.original_response()
    await msg.edit(embed=embed)


@bot.tree.command(name="inventar", description="🎒 Pogledaj ribolovni inventar")
async def cmd_inventar(inter: discord.Interaction):
    await inter.response.send_message(embed=inv_embed(str(inter.user.id), inter.user.display_name))


# ─── ECONOMY commands ──────────────────────────────────────────────────────────

@bot.tree.command(name="balans", description="🔥 Pogledaj balans novca")
@app_commands.describe(korisnik="Korisnik čiji balans gledaš")
async def cmd_balans(inter: discord.Interaction, korisnik: discord.User = None):
    t = korisnik or inter.user
    bal = get_balance(str(t.id))
    e = discord.Embed(title="🔥 Balans", description=f"💰 **{t.display_name}** ima **{bal:,} 🔥**", color=0xF1C40F)
    e.set_thumbnail(url=t.display_avatar.url)
    await inter.response.send_message(embed=e)


@bot.tree.command(name="daj", description="🎁 Pošalji novac korisniku")
@app_commands.describe(korisnik="Primatelj", iznos="Iznos")
async def cmd_daj(inter: discord.Interaction, korisnik: discord.User, iznos: int):
    if korisnik.id == inter.user.id:
        return await inter.response.send_message("Ne možeš sebi slati!", ephemeral=True)
    if korisnik.bot:
        return await inter.response.send_message("Ne možeš slati botu!", ephemeral=True)
    if iznos <= 0:
        return await inter.response.send_message("Iznos mora biti > 0!", ephemeral=True)
    my_b = get_balance(str(inter.user.id))
    if my_b < iznos:
        return await inter.response.send_message(
            embed=discord.Embed(description=f"❌ Nemaš dovoljno! Balans: **{my_b:,} 🔥**", color=0xE74C3C),
            ephemeral=True,
        )
    add_balance(str(inter.user.id), -iznos)
    add_balance(str(korisnik.id), iznos)
    e = discord.Embed(
        title="🎁 Transfer",
        description=f"**{inter.user.display_name}** → {korisnik.mention}: **{iznos:,} 🔥**",
        color=0x2ECC71,
    )
    e.add_field(name="Tvoj balans", value=f"{get_balance(str(inter.user.id)):,} 🔥", inline=True)
    e.add_field(name=f"Balans od {korisnik.display_name}", value=f"{get_balance(str(korisnik.id)):,} 🔥", inline=True)
    await inter.response.send_message(embed=e)


# ─── SLOTS commands ────────────────────────────────────────────────────────────

@bot.tree.command(name="slots", description="🎰 Zavrti slot mašinu!")
@app_commands.describe(ulog="Iznos uloga")
async def cmd_slots(inter: discord.Interaction, ulog: int):
    uid = str(inter.user.id)
    name = inter.user.display_name
    av = str(inter.user.display_avatar.url)
    await inter.response.send_message(embed=slots_spin_embed(name, av, ulog, get_balance(uid)))
    await asyncio.sleep(1.5)
    res = play_slots(uid, ulog)
    msg = await inter.original_response()
    if "error" in res:
        await msg.edit(embed=discord.Embed(description=f"❌ {res['error']}", color=0xE74C3C))
    else:
        await msg.edit(embed=slots_result_embed(name, av, ulog, res))


# ─── BRAK commands ─────────────────────────────────────────────────────────────

@bot.tree.command(name="udaj-se", description="💍 Predloži brak korisniku")
@app_commands.describe(korisnik="Kome predlažeš brak")
async def cmd_udaj(inter: discord.Interaction, korisnik: discord.User):
    if korisnik.id == inter.user.id:
        return await inter.response.send_message("Ne možeš sam/a sa sobom!", ephemeral=True)
    if korisnik.bot:
        return await inter.response.send_message("Ne možeš za bota!", ephemeral=True)
    if get_marriage(str(inter.user.id)) or get_marriage(str(korisnik.id)):
        return await inter.response.send_message(
            embed=discord.Embed(description="❌ Jedan od vas je već u braku!", color=0xE74C3C),
            ephemeral=True,
        )
    e = discord.Embed(
        title="💍 Prijedlog za brak!",
        description=f"{inter.user.mention} se želi udati/oženiti za {korisnik.mention}!\n\n{korisnik.mention}, prihvataš? 💕",
        color=0xFF69B4,
    )
    view = ProposalView(inter.user.id, korisnik.id)
    await inter.response.send_message(content=korisnik.mention, embed=e, view=view)


@bot.tree.command(name="razvod", description="💔 Razvedi se")
async def cmd_razvod(inter: discord.Interaction):
    m = get_marriage(str(inter.user.id))
    if not m:
        return await inter.response.send_message(
            embed=discord.Embed(description="❌ Nisi u braku!", color=0xE74C3C), ephemeral=True
        )
    pid = m["partner_id"]
    try:
        partner = await bot.fetch_user(int(pid))
        p_str = partner.mention
    except Exception:
        p_str = f"<@{pid}>"
    del_marriage(str(inter.user.id))
    await inter.response.send_message(
        embed=discord.Embed(
            title="💔 Razvod",
            description=f"{inter.user.mention} i {p_str} su se razveli. 😢",
            color=0xE74C3C,
        )
    )


@bot.tree.command(name="partner", description="❤️ Pogledaj bračni status")
@app_commands.describe(korisnik="Korisnik čiji status gledaš")
async def cmd_partner(inter: discord.Interaction, korisnik: discord.User = None):
    t = korisnik or inter.user
    m = get_marriage(str(t.id))
    partner = None
    since = 0.0
    if m:
        since = m["since"]
        try:
            partner = await bot.fetch_user(int(m["partner_id"]))
        except Exception:
            pass
    await inter.response.send_message(embed=marriage_status_embed(t, partner, since))


# ═══════════════════════════════════════════════════════════════════════════════
#  START
# ═══════════════════════════════════════════════════════════════════════════════

token = os.getenv("DISCORD_TOKEN")
if not token:
    raise RuntimeError("DISCORD_TOKEN nije postavljen!")

bot.run(token)
