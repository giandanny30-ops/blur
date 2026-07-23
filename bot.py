"""
Squad Discord Bot — v2
Prefix: -
Igre: Kaladont, Brojanje, Pecanje, Brak, Slots
Extras: Welcome, Staff Prijava, Pravila, Info, Help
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
from discord.ui import Modal, TextInput, View, Button

# ═══════════════════════════════════════════════════════════════════════════════
#  KONSTANTE — boje i slike
# ═══════════════════════════════════════════════════════════════════════════════

C_PURPLE = 0x9B59B6
C_BLUE   = 0x3498DB
C_GREEN  = 0x2ECC71
C_RED    = 0xE74C3C
C_GOLD   = 0xF1C40F
C_PINK   = 0xFF69B4
C_ORANGE = 0xE67E22
C_GRAY   = 0x95A5A6
C_DARK   = 0x2C3E50
C_TEAL   = 0x1ABC9C

PENGUIN  = "https://i.imgur.com/6WJ7aQP.png"

# Kanali (promijeni ID-eve prema svom serveru)
WELCOME_CHANNEL_NAME   = "dobrodošli"       # ili "welcome"
STAFF_LOG_CHANNEL_NAME = "staff-prijave"    # gdje stižu prijave
RULES_CHANNEL_NAME     = "pravila"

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

def set_inv(uid: str, inv: list) -> None:
    _store["fish_inventory"][uid] = inv
    _save()

def add_inv(uid: str, fish: dict) -> None:
    inv = get_inv(uid)
    for f in inv:
        if f["name"] == fish["name"]:
            f["count"] += 1
            set_inv(uid, inv)
            return
    inv.append({**fish, "count": 1})
    set_inv(uid, inv)

def sell_inv(uid: str) -> int:
    inv = get_inv(uid)
    if not inv:
        return 0
    total = sum(f["value"] * f["count"] for f in inv)
    set_inv(uid, [])
    add_balance(uid, total)
    return total


# ═══════════════════════════════════════════════════════════════════════════════
#  HELPER — lijepi embed
# ═══════════════════════════════════════════════════════════════════════════════

def base_embed(title: str = "", description: str = "", color: int = C_BLUE) -> discord.Embed:
    e = discord.Embed(title=title, description=description, color=color)
    e.set_footer(text="Squad Bot • squad.gg")
    return e


# ═══════════════════════════════════════════════════════════════════════════════
#  KALADONT
# ═══════════════════════════════════════════════════════════════════════════════

def k_required(word: str) -> str:
    """Zadnja 2 slova, normalizovana."""
    return word[-2:].upper()


def _normalize(text: str) -> str:
    return (text.lower()
            .replace("č", "c").replace("ć", "c")
            .replace("š", "s").replace("đ", "d").replace("ž", "z"))


async def kaladont_on_message(message: discord.Message) -> None:
    if message.author.bot or not message.guild:
        return
    cid = str(message.channel.id)
    game = get_kaladont(cid)
    if not game:
        return

    text = message.content.strip()
    # Ignorišemo poruke s razmacima, brojevima, itd. — normalan chat
    if " " in text or not _normalize(text).isalpha() or len(text) < 2:
        return

    word = text.upper()
    req  = k_required(game["last_word"])

    # Samo reagujemo ako riječ počinje ispravnim slogovima
    if not word.startswith(req):
        return  # ignorišemo — normalan chat

    # Isti igrač ne može dva puta zaredom
    if message.author.id == game["last_uid"]:
        await message.add_reaction("⛔")
        await message.channel.send(
            embed=discord.Embed(
                description=f"⛔ **{message.author.display_name}**, ne možeš igrati dva puta zaredom!",
                color=C_RED,
            ),
            delete_after=5,
        )
        return

    # Ispravna riječ ✅
    chain = game["chain"] + 1
    nxt   = k_required(word)
    set_kaladont(cid, {"last_word": word, "last_uid": message.author.id, "chain": chain})
    add_balance(str(message.author.id), 10)
    await message.add_reaction("✅")

    # Mali embed — kao na screenshotu
    e = discord.Embed(
        description=f"✅ **{word}** — sljedeća mora početi sa **{nxt}**",
        color=C_PURPLE,
    )
    e.set_footer(text=f"Kaladont • Niz #{chain} • {message.author.display_name} • +10 🔥")
    await message.channel.send(embed=e)


# ═══════════════════════════════════════════════════════════════════════════════
#  BROJANJE
# ═══════════════════════════════════════════════════════════════════════════════

async def brojanje_on_message(message: discord.Message) -> None:
    if message.author.bot or not message.guild:
        return
    cid   = str(message.channel.id)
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
            title="❌ Pogrešan broj!",
            description=(
                f"**{message.author.display_name}** je pogriješio/la!\n"
                f"Trebao: **{expected}**, rekao: **{num}**\n"
                f"Brojanje resetovano na **0**!"
            ),
            color=C_RED,
        )
        await message.channel.send(embed=e)
        return
    if str(message.author.id) == state.get("last_uid"):
        await message.add_reaction("⛔")
        return
    set_brojanje(cid, {"enabled": True, "count": num, "last_uid": str(message.author.id)})
    await message.add_reaction("✅")


# ═══════════════════════════════════════════════════════════════════════════════
#  PECANJE
# ═══════════════════════════════════════════════════════════════════════════════

FISH_TABLE = [
    {"emoji": "🥾",  "name": "Stara cipela",  "value": 5,    "chance": 0.10, "rarity": "🗑️ Smeće",        "color": C_GRAY},
    {"emoji": "🗑️",  "name": "Kanta smeća",   "value": 3,    "chance": 0.08, "rarity": "🗑️ Smeće",        "color": C_GRAY},
    {"emoji": "🐟",  "name": "Skuša",          "value": 50,   "chance": 0.25, "rarity": "⚪ Obična",       "color": C_BLUE},
    {"emoji": "🐠",  "name": "Tropska riba",   "value": 100,  "chance": 0.18, "rarity": "🟢 Neobična",     "color": C_ORANGE},
    {"emoji": "🐡",  "name": "Riba balon",     "value": 75,   "chance": 0.14, "rarity": "🟢 Neobična",     "color": C_ORANGE},
    {"emoji": "🦀",  "name": "Rak",            "value": 120,  "chance": 0.09, "rarity": "🔵 Rijetka",      "color": C_RED},
    {"emoji": "🦑",  "name": "Lignja",         "value": 150,  "chance": 0.06, "rarity": "🔵 Rijetka",      "color": C_PURPLE},
    {"emoji": "🐙",  "name": "Hobotnica",      "value": 200,  "chance": 0.04, "rarity": "🟣 Epska",        "color": C_PURPLE},
    {"emoji": "🦞",  "name": "Jastog",         "value": 300,  "chance": 0.015,"rarity": "🟣 Epska",        "color": C_RED},
    {"emoji": "🦈",  "name": "Morski pas",     "value": 500,  "chance": 0.008,"rarity": "🟡 Legendarna",   "color": C_DARK},
    {"emoji": "💰",  "name": "Vreća novca",    "value": 1000, "chance": 0.002,"rarity": "✨ ULTRA RIJETKA","color": C_GOLD},
]
FISHING_CD = 30  # sekundi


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
    add_inv(uid, {"emoji": caught["emoji"], "name": caught["name"], "value": caught["value"]})
    return {"caught": caught, "balance": get_balance(uid)}


# ═══════════════════════════════════════════════════════════════════════════════
#  SLOTS
# ═══════════════════════════════════════════════════════════════════════════════

SLOT_SYMS    = ["💎", "7️⃣", "🍒", "🍋", "🔔", "⭐", "🍀"]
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
    if bet <= 0:        return {"error": "Ulog mora biti veći od 0!"}
    if bet > bal:       return {"error": f"Nemaš dovoljno 🔥! Imaš: **{bal:,} 🔥**"}
    if bet > 1_000_000: return {"error": "Maksimalni ulog je **1.000.000 🔥**!"}
    remove_balance(uid, bet)
    s1, s2, s3 = _slot_spin()
    mult   = _slot_mult(s1, s2, s3)
    payout = int(bet * mult)
    if payout > 0:
        add_balance(uid, payout)
    return {
        "symbols": (s1, s2, s3), "multiplier": mult,
        "payout": payout, "net": payout - bet,
        "balance": get_balance(uid), "won": payout >= bet,
    }


# ═══════════════════════════════════════════════════════════════════════════════
#  BRAK — Views
# ═══════════════════════════════════════════════════════════════════════════════

class ProposalView(View):
    def __init__(self, from_id: int, to_id: int):
        super().__init__(timeout=60)
        self.from_id = from_id
        self.to_id   = to_id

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
            description=(
                f"🎊 Čestitamo!\n"
                f"{fu} i {inter.user.mention} su sada **u braku**! 💕\n"
                f"Neka vam je sretno! 🥂"
            ),
            color=C_PINK,
        )
        self.stop()
        await inter.response.edit_message(embed=e, view=None)

    @discord.ui.button(label="💔 Odbijam", style=discord.ButtonStyle.danger)
    async def decline(self, inter: discord.Interaction, _btn):
        if inter.user.id != self.to_id:
            await inter.response.send_message("Ovaj prijedlog nije za tebe!", ephemeral=True)
            return
        e = discord.Embed(description=f"💔 {inter.user.mention} je odbio/la prijedlog.", color=C_RED)
        self.stop()
        await inter.response.edit_message(embed=e, view=None)


# ═══════════════════════════════════════════════════════════════════════════════
#  STAFF PRIJAVA — Modal + View
# ═══════════════════════════════════════════════════════════════════════════════

class StaffModal(Modal, title="📋 Staff Prijava"):
    ime      = TextInput(label="Ime i prezime / nadimak",       placeholder="Kako se zoveš?",              max_length=50)
    godine   = TextInput(label="Godine",                         placeholder="Koliko imaš godina?",         max_length=3)
    iskustvo = TextInput(label="Iskustvo (moderacija, bots...)", placeholder="Opiši iskustvo...",           style=discord.TextStyle.paragraph, max_length=500)
    razlog   = TextInput(label="Zašto želiš biti Staff?",       placeholder="Motivacija, planovi...",      style=discord.TextStyle.paragraph, max_length=1000)
    dostupnost = TextInput(label="Dostupnost (sati/dan)",        placeholder="Npr. 3-5 sati dnevno",        max_length=100)

    async def on_submit(self, inter: discord.Interaction):
        # Šalji prijavu u staff kanal
        log_ch = discord.utils.get(inter.guild.text_channels, name=STAFF_LOG_CHANNEL_NAME)

        e = discord.Embed(
            title="📋 Nova Staff Prijava",
            color=C_GOLD,
            timestamp=datetime.datetime.utcnow(),
        )
        e.set_author(name=str(inter.user), icon_url=inter.user.display_avatar.url)
        e.add_field(name="👤 Ime / Nadimak",       value=self.ime.value,         inline=True)
        e.add_field(name="🎂 Godine",               value=self.godine.value,      inline=True)
        e.add_field(name="💼 Iskustvo",             value=self.iskustvo.value,    inline=False)
        e.add_field(name="💬 Zašto Staff?",         value=self.razlog.value,      inline=False)
        e.add_field(name="⏰ Dostupnost",           value=self.dostupnost.value,  inline=True)
        e.add_field(name="🆔 Discord ID",           value=str(inter.user.id),     inline=True)
        e.set_footer(text=f"Prijava od: {inter.user} • ID: {inter.user.id}")

        if log_ch:
            await log_ch.send(embed=e)
            await inter.response.send_message(
                embed=discord.Embed(
                    title="✅ Prijava poslana!",
                    description=(
                        "Hvala na prijavi! Staff tim će je pregledati uskoro.\n"
                        "Bit ćeš kontaktiran/a putem DM-a."
                    ),
                    color=C_GREEN,
                ),
                ephemeral=True,
            )
        else:
            # Ako kanal ne postoji, šalji adminu u DM ili samo potvrdi
            await inter.response.send_message(
                embed=discord.Embed(
                    title="✅ Prijava primljena!",
                    description="Hvala! Staff tim će te kontaktirati.\n*(Napomena: kreiraj kanal `staff-prijave` za bolje praćenje)*",
                    color=C_GREEN,
                ),
                ephemeral=True,
            )


class StaffApplyView(View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="📋 Prijavi se za Staff",
        style=discord.ButtonStyle.primary,
        custom_id="staff_apply_btn",
        emoji="📋",
    )
    async def apply_btn(self, inter: discord.Interaction, _btn):
        await inter.response.send_modal(StaffModal())


# ═══════════════════════════════════════════════════════════════════════════════
#  BOT SETUP
# ═══════════════════════════════════════════════════════════════════════════════

intents = discord.Intents.default()
intents.message_content = True
intents.messages        = True
intents.members         = True

bot = commands.Bot(command_prefix="-", intents=intents, help_command=None)
_load()


@bot.event
async def on_ready():
    print(f"✅ Bot pokrenut kao {bot.user} ({bot.user.id})")
    bot.add_view(StaffApplyView())
    try:
        synced = await bot.tree.sync()
        print(f"✅ Synced {len(synced)} slash komandi")
    except Exception as ex:
        print(f"❌ Greška pri sync: {ex}")


# ─── Welcome ──────────────────────────────────────────────────────────────────

@bot.event
async def on_member_join(member: discord.Member):
    guild = member.guild
    ch = discord.utils.get(guild.text_channels, name=WELCOME_CHANNEL_NAME)
    if not ch:
        # Pokušaj system channel
        ch = guild.system_channel
    if not ch:
        return

    e = discord.Embed(
        title=f"👋 Dobrodošao/la na {guild.name}!",
        description=(
            f"Hej {member.mention}, drago nam je što si tu! 🎉\n\n"
            f"📜 Pročitaj **#pravila** prije svega\n"
            f"💬 Predstavi se u **#opšte**\n"
            f"🎮 Zabavi se s igrama: `-pecaj`, `-slots`, `-kaladont`\n\n"
            f"Uživaj na **{guild.name}**! 🚀"
        ),
        color=C_TEAL,
        timestamp=datetime.datetime.utcnow(),
    )
    e.set_thumbnail(url=member.display_avatar.url)
    e.set_footer(text=f"Članova: {guild.member_count}")
    await ch.send(embed=e)


# ─── on_message ───────────────────────────────────────────────────────────────

@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return
    await asyncio.gather(
        kaladont_on_message(message),
        brojanje_on_message(message),
    )
    await bot.process_commands(message)


# ═══════════════════════════════════════════════════════════════════════════════
#  KOMANDE — KALADONT (prefix -)
# ═══════════════════════════════════════════════════════════════════════════════

@bot.group(name="kaladont", invoke_without_command=True)
async def kaladont_grp(ctx: commands.Context):
    e = discord.Embed(
        title="🎮 Kaladont — Pomoć",
        description=(
            "**Igra lanca riječi!**\n\n"
            "**Komande:**\n"
            "`-kaladont start <riječ>` — pokreni igru\n"
            "`-kaladont stop` — završi igru\n\n"
            "**Pravila:**\n"
            "• Svaka nova riječ mora počinjati sa **zadnja 2 slova** prethodne\n"
            "• Isti igrač **ne može** igrati dva puta zaredom\n"
            "• Ispravna riječ donosi **+10 🔥**\n"
            "• Normalan chat u kanalu je dozvoljen!\n\n"
            "**Primjer:** `LJETO` → `TOPOLA` → `LACAK` → ..."
        ),
        color=C_PURPLE,
    )
    e.set_thumbnail(url=PENGUIN)
    await ctx.send(embed=e)


@kaladont_grp.command(name="start")
async def kaladont_start(ctx: commands.Context, *, rijec: str):
    cid = str(ctx.channel.id)
    if get_kaladont(cid):
        await ctx.send(embed=discord.Embed(
            description="❌ Kaladont je već aktivan! Završi ga s `-kaladont stop`.",
            color=C_RED,
        ))
        return
    rijec = rijec.strip()
    if len(rijec) < 2:
        await ctx.send(embed=discord.Embed(
            description="❌ Početna riječ mora imati najmanje 2 slova!",
            color=C_RED,
        ))
        return
    word = rijec.upper()
    nxt  = k_required(word)
    set_kaladont(cid, {"last_word": word, "last_uid": ctx.author.id, "chain": 1})

    e = discord.Embed(
        title="🎮 Kaladont — Igra počela!",
        description=(
            f"Ukucaj bilo koju riječ za nastavak.\n"
            f"Svaka sljedeća mora početi sa **zadnja 2 slova** prethodne."
        ),
        color=C_PURPLE,
    )
    e.add_field(name="▶ Prva riječ",         value=f"`{word}`",          inline=True)
    e.add_field(name="📢 Pokrenuo/la",       value=ctx.author.mention,   inline=True)
    e.add_field(name="➡ Sljedeća počinje sa", value=f"## {nxt}",         inline=False)
    e.set_thumbnail(url=PENGUIN)
    e.set_footer(text="Normalan chat je dozvoljen • Griješna riječ → ❌")
    await ctx.send(embed=e)


@kaladont_grp.command(name="stop")
async def kaladont_stop(ctx: commands.Context):
    cid  = str(ctx.channel.id)
    game = del_kaladont(cid)
    if not game:
        await ctx.send(embed=discord.Embed(
            description="❌ Nema aktivne kaladont igre u ovom kanalu.",
            color=C_RED,
        ))
        return
    e = discord.Embed(
        title="🎮 Kaladont — Završeno!",
        description=(
            f"Igra završena!\n"
            f"**Zadnja riječ:** `{game['last_word']}`\n"
            f"**Ukupan niz:** #{game['chain']}"
        ),
        color=C_RED,
    )
    e.set_footer(text=f"Završio/la: {ctx.author.display_name}")
    await ctx.send(embed=e)


# ═══════════════════════════════════════════════════════════════════════════════
#  KOMANDE — BROJANJE (prefix -)
# ═══════════════════════════════════════════════════════════════════════════════

@bot.group(name="brojanje", invoke_without_command=True)
async def brojanje_grp(ctx: commands.Context):
    s = get_brojanje(str(ctx.channel.id))
    e = discord.Embed(title="🔢 Brojanje", color=C_BLUE)
    e.add_field(name="Status",     value="✅ Aktivno" if s["enabled"] else "❌ Neaktivno", inline=True)
    e.add_field(name="Trenutni",   value=f"**{s['count']}**",        inline=True)
    e.add_field(name="Sljedeći",   value=f"**{s['count']+1}**",      inline=True)
    e.set_footer(text="Komande: enable | disable | reset | status")
    await ctx.send(embed=e)


@brojanje_grp.command(name="enable")
async def br_enable(ctx: commands.Context):
    s = get_brojanje(str(ctx.channel.id))
    s["enabled"] = True
    set_brojanje(str(ctx.channel.id), s)
    e = discord.Embed(
        title="🔢 Brojanje uključeno!",
        description="Aktivno u ovom kanalu. Počnite od **1**!\n• Isti korisnik ne može pisati dva puta zaredom\n• Pogrešan broj resetuje na 0!",
        color=C_GREEN,
    )
    await ctx.send(embed=e)


@brojanje_grp.command(name="disable")
async def br_disable(ctx: commands.Context):
    s = get_brojanje(str(ctx.channel.id))
    s["enabled"] = False
    set_brojanje(str(ctx.channel.id), s)
    await ctx.send(embed=discord.Embed(title="🔢 Brojanje isključeno", color=C_RED))


@brojanje_grp.command(name="reset")
async def br_reset(ctx: commands.Context):
    set_brojanje(str(ctx.channel.id), {"enabled": True, "count": 0, "last_uid": None})
    await ctx.send(embed=discord.Embed(
        title="🔢 Resetovano!",
        description="Počnite od **1**!",
        color=C_ORANGE,
    ))


# ═══════════════════════════════════════════════════════════════════════════════
#  KOMANDE — PECANJE (prefix -)
# ═══════════════════════════════════════════════════════════════════════════════

@bot.command(name="pecaj")
async def cmd_pecaj(ctx: commands.Context):
    uid = str(ctx.author.id)
    cd  = fishing_cooldown_left(uid)
    if cd > 0:
        e = discord.Embed(
            title="🎣 Pecanje — Hlađenje",
            description=f"⏳ Čekaj još **{int(cd)+1}s** prije sljedećeg bacanja!",
            color=C_RED,
        )
        e.set_footer(text=f"Pecač: {ctx.author.display_name} • CD: {FISHING_CD}s")
        await ctx.send(embed=e)
        return

    msg = await ctx.send(embed=discord.Embed(
        title="🎣 Pecanje",
        description="🎣 Bacio/la si štap u vodu... čekaj malo...",
        color=C_BLUE,
    ))
    await asyncio.sleep(2)

    result = do_fish(uid)
    caught = result["caught"]
    val    = caught["value"]

    if val >= 500:
        desc = f"🎉 **NEVJEROVATNO!** Uhvatio/la si {caught['emoji']} **{caught['name']}**!\n\n💰 Vrijednost: **{val} 🔥** *(prodaj s `-prodaj`)*"
    elif val <= 10:
        desc = f"Uhvatio/la si {caught['emoji']} **{caught['name']}**... Bar nešto 😅\n\n💰 Vrijednost: **{val} 🔥** *(prodaj s `-prodaj`)*"
    else:
        desc = f"Uhvatio/la si {caught['emoji']} **{caught['name']}**!\n\n💰 Vrijednost: **{val} 🔥** *(prodaj s `-prodaj`)*"

    e = discord.Embed(title="🎣 Ulov!", description=desc, color=caught["color"])
    e.add_field(name="🏷️ Rijedkost",   value=caught["rarity"],       inline=True)
    e.add_field(name="💎 Vrijednost",  value=f"{val} 🔥",            inline=True)
    e.add_field(name="💡 Savjet",      value="`-inventar` za pregled • `-prodaj` za prodaju", inline=False)
    e.set_thumbnail(url=ctx.author.display_avatar.url)
    e.set_footer(text=f"Pecač: {ctx.author.display_name} • Hlađenje: {FISHING_CD}s")
    await msg.edit(embed=e)


@bot.command(name="inventar")
async def cmd_inventar(ctx: commands.Context):
    uid = str(ctx.author.id)
    inv = get_inv(uid)
    bal = get_balance(uid)

    if not inv:
        e = discord.Embed(
            title="🎣 Ribolovni inventar",
            description="Inventar je prazan!\nIdi pecati: `-pecaj` 🎣",
            color=C_BLUE,
        )
        e.set_thumbnail(url=ctx.author.display_avatar.url)
        e.set_footer(text=f"Pecač: {ctx.author.display_name}")
        await ctx.send(embed=e)
        return

    total_worth = sum(f["value"] * f["count"] for f in inv)
    lines = [
        f"{f['emoji']} **{f['name']}** ×{f['count']} — **{f['value'] * f['count']} 🔥**"
        for f in sorted(inv, key=lambda x: -x["value"])
    ]
    e = discord.Embed(
        title="🎣 Ribolovni inventar",
        description="\n".join(lines),
        color=C_BLUE,
    )
    e.add_field(name="💎 Ukupna vrijednost ulova", value=f"**{total_worth:,} 🔥**",  inline=True)
    e.add_field(name="🔥 Balans",                   value=f"**{bal:,} 🔥**",         inline=True)
    e.add_field(name="💡 Prodaj sve",               value="`-prodaj`",               inline=True)
    e.set_thumbnail(url=ctx.author.display_avatar.url)
    e.set_footer(text=f"Pecač: {ctx.author.display_name}")
    await ctx.send(embed=e)


@bot.command(name="prodaj")
async def cmd_prodaj(ctx: commands.Context):
    uid = str(ctx.author.id)
    inv = get_inv(uid)
    if not inv:
        await ctx.send(embed=discord.Embed(
            description="❌ Nemaš ništa za prodati! Idi pecati: `-pecaj`",
            color=C_RED,
        ))
        return
    total = sell_inv(uid)
    e = discord.Embed(
        title="💰 Prodano!",
        description=f"Prodao/la si sav ulov za **{total:,} 🔥**!",
        color=C_GOLD,
    )
    e.add_field(name="🔥 Novi balans", value=f"**{get_balance(uid):,} 🔥**", inline=True)
    e.set_footer(text=f"Prodavač: {ctx.author.display_name}")
    await ctx.send(embed=e)


@bot.command(name="ljestvica", aliases=["top", "leaderboard"])
async def cmd_ljestvica(ctx: commands.Context):
    eco = _store["economy"]
    if not eco:
        await ctx.send(embed=discord.Embed(description="Još nema podataka!", color=C_GRAY))
        return
    top = sorted(eco.items(), key=lambda x: -x[1])[:10]
    lines = []
    medals = ["🥇", "🥈", "🥉"]
    for i, (uid, bal) in enumerate(top):
        medal = medals[i] if i < 3 else f"`#{i+1}`"
        try:
            user = await bot.fetch_user(int(uid))
            name = user.display_name
        except Exception:
            name = f"<@{uid}>"
        lines.append(f"{medal} **{name}** — {bal:,} 🔥")
    e = discord.Embed(
        title="🏆 Ljestvica bogatih",
        description="\n".join(lines),
        color=C_GOLD,
    )
    e.set_footer(text="Top 10 najbogatijih na serveru")
    await ctx.send(embed=e)


# ═══════════════════════════════════════════════════════════════════════════════
#  KOMANDE — EKONOMIJA (prefix -)
# ═══════════════════════════════════════════════════════════════════════════════

@bot.command(name="balans", aliases=["bal", "novac"])
async def cmd_balans(ctx: commands.Context, korisnik: discord.User = None):
    t   = korisnik or ctx.author
    bal = get_balance(str(t.id))
    e   = discord.Embed(
        title="🔥 Balans",
        description=f"💰 **{t.display_name}** ima **{bal:,} 🔥**",
        color=C_GOLD,
    )
    e.set_thumbnail(url=t.display_avatar.url)
    e.set_footer(text="Zaradi više: -pecaj, -slots, -kaladont")
    await ctx.send(embed=e)


@bot.command(name="daj", aliases=["transfer"])
async def cmd_daj(ctx: commands.Context, korisnik: discord.User, iznos: int):
    if korisnik.id == ctx.author.id:
        return await ctx.send(embed=discord.Embed(description="❌ Ne možeš sebi slati!", color=C_RED))
    if korisnik.bot:
        return await ctx.send(embed=discord.Embed(description="❌ Ne možeš slati botu!", color=C_RED))
    if iznos <= 0:
        return await ctx.send(embed=discord.Embed(description="❌ Iznos mora biti > 0!", color=C_RED))
    my_b = get_balance(str(ctx.author.id))
    if my_b < iznos:
        return await ctx.send(embed=discord.Embed(
            description=f"❌ Nemaš dovoljno! Balans: **{my_b:,} 🔥**",
            color=C_RED,
        ))
    add_balance(str(ctx.author.id), -iznos)
    add_balance(str(korisnik.id), iznos)
    e = discord.Embed(
        title="🎁 Transfer završen!",
        description=f"**{ctx.author.display_name}** → {korisnik.mention}: **{iznos:,} 🔥**",
        color=C_GREEN,
    )
    e.add_field(name="Tvoj balans",                       value=f"{get_balance(str(ctx.author.id)):,} 🔥", inline=True)
    e.add_field(name=f"Balans od {korisnik.display_name}", value=f"{get_balance(str(korisnik.id)):,} 🔥", inline=True)
    await ctx.send(embed=e)


# ═══════════════════════════════════════════════════════════════════════════════
#  KOMANDE — SLOTS (prefix -)
# ═══════════════════════════════════════════════════════════════════════════════

@bot.command(name="slots")
async def cmd_slots(ctx: commands.Context, ulog: int):
    uid  = str(ctx.author.id)
    name = ctx.author.display_name
    av   = str(ctx.author.display_avatar.url)

    spin_e = discord.Embed(
        title="🎰 SLOTS — Vrte se...",
        description="```\n[ 🔄 ] [ 🔄 ] [ 🔄 ]\n```",
        color=C_GRAY,
    )
    spin_e.set_author(name=name, icon_url=av)
    spin_e.add_field(name="🟡 Ulog", value=f"**{ulog:,} 🔥**", inline=True)
    spin_e.add_field(name="🔥 Balans", value=f"**{get_balance(uid):,} 🔥**", inline=True)
    msg = await ctx.send(embed=spin_e)

    await asyncio.sleep(1.5)
    res = play_slots(uid, ulog)

    if "error" in res:
        await msg.edit(embed=discord.Embed(description=f"❌ {res['error']}", color=C_RED))
        return

    s1, s2, s3 = res["symbols"]
    mult = res["multiplier"]
    net  = res["net"]

    if mult >= 10:   color, title, footer = C_GOLD,   "🎰 SLOTS",  "🎉 JACKPOT!!!"
    elif mult >= 7:  color, title, footer = C_ORANGE, "🎰 SLOTS",  "🔥 VELIKA POBJEDA!"
    elif mult >= 3:  color, title, footer = C_GREEN,  "🎰 SLOTS",  f"✅ Pobijedio/la! (×{mult:.0f})"
    elif mult > 0:   color, title, footer = C_TEAL,   "🎰 SLOTS",  "✅ Par! Mala pobjeda~"
    else:            color, title, footer = C_RED,    "🎰 SLOTS",  "❌ Gubitak..."

    net_str = f"+{net:,}" if net >= 0 else f"{net:,}"
    result_e = discord.Embed(
        title=title,
        description=f"```\n[ {s1} ] [ {s2} ] [ {s3} ]\n```",
        color=color,
    )
    result_e.set_author(name=name, icon_url=av)
    result_e.add_field(name="🟡 Ulog",     value=f"**{ulog:,} 🔥**",                 inline=True)
    result_e.add_field(name="📈 Rezultat", value=f"**{net_str} 🔥**",                inline=True)
    result_e.add_field(name="🔥 Balans",  value=f"**{res['balance']:,} 🔥**",        inline=True)
    result_e.set_footer(text=footer)
    await msg.edit(embed=result_e)


# ═══════════════════════════════════════════════════════════════════════════════
#  KOMANDE — BRAK (prefix -)
# ═══════════════════════════════════════════════════════════════════════════════

@bot.command(name="udaj-se", aliases=["brak", "marry"])
async def cmd_udaj(ctx: commands.Context, korisnik: discord.User):
    if korisnik.id == ctx.author.id:
        return await ctx.send(embed=discord.Embed(description="❌ Ne možeš sam/a sa sobom!", color=C_RED))
    if korisnik.bot:
        return await ctx.send(embed=discord.Embed(description="❌ Ne možeš za bota!", color=C_RED))
    if get_marriage(str(ctx.author.id)) or get_marriage(str(korisnik.id)):
        return await ctx.send(embed=discord.Embed(
            description="❌ Jedan od vas je već u braku! Prvo se razvedi: `-razvod`",
            color=C_RED,
        ))
    e = discord.Embed(
        title="💍 Prijedlog za brak!",
        description=(
            f"💕 **{ctx.author.display_name}** se želi vjenčati sa {korisnik.mention}!\n\n"
            f"{korisnik.mention}, prihvataš? 💕\n\n"
            f"*Prijedlog ističe za 60 sekundi.*"
        ),
        color=C_PINK,
    )
    e.set_thumbnail(url=korisnik.display_avatar.url)
    view = ProposalView(ctx.author.id, korisnik.id)
    await ctx.send(content=korisnik.mention, embed=e, view=view)


@bot.command(name="razvod", aliases=["razvedi"])
async def cmd_razvod(ctx: commands.Context):
    m = get_marriage(str(ctx.author.id))
    if not m:
        return await ctx.send(embed=discord.Embed(description="❌ Nisi u braku!", color=C_RED))
    pid = m["partner_id"]
    try:
        partner = await bot.fetch_user(int(pid))
        p_str = partner.mention
    except Exception:
        p_str = f"<@{pid}>"
    del_marriage(str(ctx.author.id))
    e = discord.Embed(
        title="💔 Razvod",
        description=f"{ctx.author.mention} i {p_str} su se razveli. 😢",
        color=C_RED,
    )
    await ctx.send(embed=e)


@bot.command(name="partner", aliases=["bracni-status"])
async def cmd_partner(ctx: commands.Context, korisnik: discord.User = None):
    t   = korisnik or ctx.author
    m   = get_marriage(str(t.id))
    if not m:
        e = discord.Embed(
            title="💍 Bračni status",
            description=f"{t.mention} nije u braku. Koristi `-udaj-se @korisnik`! 💕",
            color=C_GRAY,
        )
        await ctx.send(embed=e)
        return
    since    = m["since"]
    since_dt = datetime.datetime.fromtimestamp(since)
    days     = (datetime.datetime.now() - since_dt).days
    try:
        partner = await bot.fetch_user(int(m["partner_id"]))
        p_str   = partner.mention
        p_av    = partner.display_avatar.url
    except Exception:
        p_str   = f"<@{m['partner_id']}>"
        p_av    = None
    e = discord.Embed(title="💍 Bračni status", color=C_PINK)
    e.set_thumbnail(url=p_av)
    e.add_field(name="❤️ U braku sa", value=p_str,                          inline=True)
    e.add_field(name="📅 Od",         value=since_dt.strftime("%d.%m.%Y."), inline=True)
    e.add_field(name="⏳ Trajanje",   value=f"{days} dan(a)",               inline=True)
    await ctx.send(embed=e)


# ═══════════════════════════════════════════════════════════════════════════════
#  KOMANDE — SERVER (prefix -)
# ═══════════════════════════════════════════════════════════════════════════════

@bot.command(name="pravila", aliases=["rules"])
async def cmd_pravila(ctx: commands.Context):
    e = discord.Embed(
        title="📜 Pravila Servera",
        description="Poštovanje pravila je **obavezno** za sve članove.",
        color=C_DARK,
    )
    pravila = [
        ("1️⃣ Poštovanje",         "Prema svim članovima odnosi se s poštovanjem. Nema vrijeđanja, diskriminacije, niti uznemiravanja."),
        ("2️⃣ Nema spama",         "Zabranjen je spam poruka, emoji-ja, GIF-ova i nepotrebnih pingova."),
        ("3️⃣ Nema NSFW",          "Zabranjeni su 18+ sadržaji izvan namjenskih kanala (ako postoje)."),
        ("4️⃣ Nema reklama",       "Zabranjeno reklamiranje Discord servera, YouTube kanala ili bilo čega bez dozvole moderacije."),
        ("5️⃣ Ispravni kanali",    "Koristi kanale za njihovu namjenu. Bot komande idi u #bot-komande."),
        ("6️⃣ Bez spoilera",       "Koristi spoiler tag za priče, filmove, igre."),
        ("7️⃣ Discord TOS",        "Svi moraju poštovati Discord Terms of Service i Community Guidelines."),
        ("8️⃣ Slušaj moderaciju",  "Upozorenja od Staff-a su obavezna. Ignorisanje = kazna."),
        ("9️⃣ Nema lažnih infoa",  "Ne širi lažne informacije, dezinformacije ili hoaxove."),
        ("🔟 Zabava za sve",       "Ovaj server postoji da bi svi uživali. Drži pozitivnu atmosferu! 🎉"),
    ]
    for name, value in pravila:
        e.add_field(name=name, value=value, inline=False)
    e.set_footer(text="Kršenje pravila = upozorenje / mute / ban • Pitanja: kontaktiraj Staff")
    await ctx.send(embed=e)


@bot.command(name="info", aliases=["serverinfo"])
async def cmd_info(ctx: commands.Context):
    g  = ctx.guild
    e  = discord.Embed(title=f"ℹ️ {g.name}", color=C_BLUE, timestamp=datetime.datetime.utcnow())
    e.set_thumbnail(url=g.icon.url if g.icon else None)
    e.add_field(name="👑 Vlasnik",        value=g.owner.mention if g.owner else "N/A",           inline=True)
    e.add_field(name="👥 Članova",        value=f"{g.member_count}",                              inline=True)
    e.add_field(name="📅 Kreiran",        value=g.created_at.strftime("%d.%m.%Y."),               inline=True)
    e.add_field(name="💬 Kanala",         value=str(len(g.text_channels)),                        inline=True)
    e.add_field(name="🔊 Voice kanala",   value=str(len(g.voice_channels)),                       inline=True)
    e.add_field(name="🎭 Uloga",          value=str(len(g.roles)),                                inline=True)
    e.add_field(name="😀 Emoji",          value=str(len(g.emojis)),                               inline=True)
    e.add_field(name="⭐ Boost level",    value=f"Level {g.premium_tier} ({g.premium_subscription_count} boosta)", inline=True)
    e.set_footer(text=f"ID: {g.id}")
    await ctx.send(embed=e)


@bot.command(name="userinfo", aliases=["korisnik"])
async def cmd_userinfo(ctx: commands.Context, korisnik: discord.Member = None):
    m  = korisnik or ctx.author
    e  = discord.Embed(title=f"👤 {m.display_name}", color=m.color, timestamp=datetime.datetime.utcnow())
    e.set_thumbnail(url=m.display_avatar.url)
    e.add_field(name="🏷️ Tag",         value=str(m),                                    inline=True)
    e.add_field(name="🆔 ID",          value=str(m.id),                                  inline=True)
    e.add_field(name="📅 Na Discordu", value=m.created_at.strftime("%d.%m.%Y."),         inline=True)
    e.add_field(name="📥 Pridružio",   value=m.joined_at.strftime("%d.%m.%Y.") if m.joined_at else "N/A", inline=True)
    e.add_field(name="🔥 Balans",      value=f"{get_balance(str(m.id)):,} 🔥",           inline=True)
    roles = [r.mention for r in reversed(m.roles) if r.name != "@everyone"]
    e.add_field(name=f"🎭 Uloge ({len(roles)})", value=" ".join(roles[:10]) if roles else "Nema", inline=False)
    e.set_footer(text=f"Zatražio: {ctx.author.display_name}")
    await ctx.send(embed=e)


@bot.command(name="ping")
async def cmd_ping(ctx: commands.Context):
    lat = round(bot.latency * 1000)
    color = C_GREEN if lat < 100 else (C_ORANGE if lat < 200 else C_RED)
    e = discord.Embed(
        title="🏓 Pong!",
        description=f"Latencija: **{lat}ms**",
        color=color,
    )
    await ctx.send(embed=e)


@bot.command(name="help", aliases=["pomoc", "komande"])
async def cmd_help(ctx: commands.Context):
    e = discord.Embed(
        title="📚 Sve komande",
        description="Prefix: **`-`**",
        color=C_PURPLE,
    )
    e.set_thumbnail(url=PENGUIN)
    e.add_field(
        name="🎮 Kaladont",
        value=(
            "`-kaladont` — pomoć\n"
            "`-kaladont start <riječ>` — pokreni\n"
            "`-kaladont stop` — završi"
        ),
        inline=False,
    )
    e.add_field(
        name="🔢 Brojanje",
        value=(
            "`-brojanje enable` — uključi\n"
            "`-brojanje disable` — isključi\n"
            "`-brojanje reset` — resetuj"
        ),
        inline=False,
    )
    e.add_field(
        name="🎣 Pecanje",
        value=(
            "`-pecaj` — baci udicu\n"
            "`-inventar` — pregled ulova\n"
            "`-prodaj` — proda sav ulov za 🔥\n"
            "`-ljestvica` — top balanse"
        ),
        inline=False,
    )
    e.add_field(
        name="💰 Ekonomija",
        value=(
            "`-balans [@user]` — provjeri balans\n"
            "`-daj @user <iznos>` — pošalji novac\n"
            "`-slots <ulog>` — slot mašina"
        ),
        inline=False,
    )
    e.add_field(
        name="💍 Brak",
        value=(
            "`-udaj-se @user` — prijedlog za brak\n"
            "`-partner [@user]` — bračni status\n"
            "`-razvod` — razvedi se"
        ),
        inline=False,
    )
    e.add_field(
        name="🏠 Server",
        value=(
            "`-pravila` — pravila servera\n"
            "`-info` — info o serveru\n"
            "`-userinfo [@user]` — info o korisniku\n"
            "`-ping` — latencija bota\n"
            "`-staff` — prijava za Staff"
        ),
        inline=False,
    )
    e.set_footer(text="Squad Bot • sva prava zadržana")
    await ctx.send(embed=e)


# ─── STAFF PRIJAVA command ────────────────────────────────────────────────────

@bot.command(name="staff", aliases=["staff-prijava", "apply"])
async def cmd_staff(ctx: commands.Context):
    e = discord.Embed(
        title="🛡️ Staff Tim — Prijava",
        description=(
            "Zanima te pozicija u Staff timu?\n\n"
            "**Što tražimo:**\n"
            "• Aktivnost na serveru\n"
            "• Poštovanje pravila\n"
            "• Iskustvo u moderaciji (nije obavezno)\n"
            "• Odgovoran odnos prema zajednici\n\n"
            "Klikni dugme ispod i popuni prijavu! 👇"
        ),
        color=C_GOLD,
    )
    e.set_footer(text="Prijave se razmatraju u roku od 48h")
    await ctx.send(embed=e, view=StaffApplyView())


# ═══════════════════════════════════════════════════════════════════════════════
#  START
# ═══════════════════════════════════════════════════════════════════════════════

token = os.getenv("DISCORD_TOKEN")
if not token:
    raise RuntimeError("DISCORD_TOKEN nije postavljen! Dodaj ga u Railway Variables.")

bot.run(token)
