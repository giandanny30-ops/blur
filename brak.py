import random
import time
import discord
import store

COOLDOWN = 30  # seconds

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


def _catch() -> dict:
    r = random.random()
    cumulative = 0.0
    for fish in FISH_TABLE:
        cumulative += fish["chance"]
        if r < cumulative:
            return fish
    return FISH_TABLE[2]


def cooldown_left(user_id: str) -> float:
    last = store.get_fishing_cooldown(user_id)
    diff = COOLDOWN - (time.time() - last)
    return max(0.0, diff)


def fish(user_id: str) -> dict:
    """Returns result dict with keys: cooldown_left OR caught fish info."""
    cd = cooldown_left(user_id)
    if cd > 0:
        return {"cooldown": cd}

    caught = _catch()
    store.set_fishing_cooldown(user_id, time.time())
    store.add_balance(user_id, caught["value"])
    store.add_to_inventory(user_id, {
        "emoji": caught["emoji"],
        "name": caught["name"],
        "value": caught["value"],
    })
    return {"caught": caught, "balance": store.get_balance(user_id)}


def build_result_embed(display_name: str, result: dict) -> discord.Embed:
    if "cooldown" in result:
        secs = int(result["cooldown"]) + 1
        embed = discord.Embed(
            title="🎣 Pecanje",
            description=f"⏳ Čekaj još **{secs}s** prije sljedećeg bacanja!",
            color=0xE74C3C,
        )
        embed.set_footer(text=f"Pecač: {display_name}")
        return embed

    caught = result["caught"]
    balance = result["balance"]
    val = caught["value"]

    if val >= 1000:
        desc = f"🎉 **NEVJEROVATNO!** Uhvatio/la si {caught['emoji']} **{caught['name']}**!\n\n💰 Zarađeno: **+{val} 🔥**"
    elif val <= 10:
        desc = f"Uhvatio/la si {caught['emoji']} **{caught['name']}**... Bar nešto 😅\n\n💰 Prodato za: **+{val} 🔥**"
    else:
        desc = f"Uhvatio/la si {caught['emoji']} **{caught['name']}**!\n\n💰 Zarađeno: **+{val} 🔥**"

    embed = discord.Embed(title="🎣 Pecanje", description=desc, color=caught["color"])
    embed.add_field(name="🏷️ Rijedkost", value=caught["rarity"], inline=True)
    embed.add_field(name="💎 Vrijednost", value=f"{val} 🔥", inline=True)
    embed.add_field(name="🔥 Balans", value=f"{balance:,} 🔥", inline=True)
    embed.set_footer(text=f"Pecač: {display_name} • Hlađenje: {COOLDOWN}s")
    return embed


def build_inventory_embed(user_id: str, display_name: str) -> discord.Embed:
    inv = store.get_fish_inventory(user_id)
    balance = store.get_balance(user_id)

    if not inv:
        embed = discord.Embed(
            title="🎣 Ribolovni inventar",
            description="Nemaš ništa u inventaru! Idi pecati! `/pecaj`",
            color=0x3498DB,
        )
        embed.set_footer(text=f"Pecač: {display_name}")
        return embed

    sorted_inv = sorted(inv, key=lambda x: -x["value"])
    lines = [f"{f['emoji']} **{f['name']}** ×{f['count']} — {f['value'] * f['count']} 🔥" for f in sorted_inv]
    embed = discord.Embed(title="🎣 Ribolovni inventar", description="\n".join(lines), color=0x3498DB)
    embed.add_field(name="🔥 Ukupni balans", value=f"{balance:,} 🔥")
    embed.set_footer(text=f"Pecač: {display_name}")
    return embed
