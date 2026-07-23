import random
import discord
import store

SYMBOLS = ["💎", "7️⃣", "🍒", "🍋", "🔔", "⭐", "🍀"]
WEIGHTS = [2, 5, 15, 20, 20, 20, 18]


def _spin() -> tuple[str, str, str]:
    s1, s2, s3 = random.choices(SYMBOLS, weights=WEIGHTS, k=3)
    return s1, s2, s3


def _multiplier(s1: str, s2: str, s3: str) -> float:
    if s1 == s2 == s3:
        if s1 == "💎": return 10
        if s1 == "7️⃣": return 7
        if s1 == "🍒": return 4
        return 3
    if s1 == s2 or s2 == s3 or s1 == s3:
        return 1.5
    return 0


def play(user_id: str, bet: int) -> dict:
    balance = store.get_balance(user_id)
    if bet <= 0:
        return {"error": "Ulog mora biti veći od 0!"}
    if bet > balance:
        return {"error": f"Nemaš dovoljno 🔥! Tvoj balans: **{balance:,} 🔥**"}
    if bet > 1_000_000:
        return {"error": "Maksimalni ulog je **1.000.000 🔥**!"}

    store.remove_balance(user_id, bet)
    s1, s2, s3 = _spin()
    mult = _multiplier(s1, s2, s3)
    payout = int(bet * mult)
    if payout > 0:
        store.add_balance(user_id, payout)

    return {
        "symbols": (s1, s2, s3),
        "multiplier": mult,
        "payout": payout,
        "net": payout - bet,
        "balance": store.get_balance(user_id),
        "won": payout >= bet,
    }


def spin_embed(display_name: str, avatar_url: str | None, bet: int, balance: int) -> discord.Embed:
    embed = discord.Embed(title="🎰  SLOTS", description="[ 🔄 ] [ 🔄 ] [ 🔄 ]", color=0x7F8C8D)
    embed.set_author(name=display_name, icon_url=avatar_url)
    embed.add_field(
        name="\u200b",
        value=f"🟡 | Ulog: **{bet:,}** • 🔥 | Balans: **{balance:,}**",
        inline=False,
    )
    embed.set_footer(text="Vrte se...")
    return embed


def result_embed(display_name: str, avatar_url: str | None, bet: int, result: dict) -> discord.Embed:
    s1, s2, s3 = result["symbols"]
    display = f"[ {s1} ] [ {s2} ] [ {s3} ]"
    mult = result["multiplier"]
    balance = result["balance"]

    if mult >= 10:
        color, footer = 0xF1C40F, "🎉 JACKPOT!!!"
    elif mult >= 7:
        color, footer = 0xF39C12, "🔥 VELIKA POBJEDA!"
    elif mult >= 3:
        color, footer = 0x2ECC71, f"✅ Pobijedio/la! (×{mult:.0f})"
    elif mult > 0:
        color, footer = 0x27AE60, "✅ Par! Skoro pa!"
    else:
        color, footer = 0xE74C3C, "❌ Gubitak..."

    embed = discord.Embed(title="🎰  SLOTS", description=display, color=color)
    embed.set_author(name=display_name, icon_url=avatar_url)
    embed.add_field(
        name="\u200b",
        value=f"🟡 | Ulog: **{bet:,}** • 🔥 | Balans: **{balance:,}**",
        inline=False,
    )
    embed.set_footer(text=footer)
    return embed
