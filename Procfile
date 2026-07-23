import os
import asyncio
import discord
from discord import app_commands
from discord.ext import commands

import store
from games import kaladont, brojanje, pecanje, brak, slots

# ─── Setup ────────────────────────────────────────────────────────────────────

intents = discord.Intents.default()
intents.message_content = True
intents.messages = True

bot = commands.Bot(command_prefix="!", intents=intents)
store.load()


# ─── Events ───────────────────────────────────────────────────────────────────

@bot.event
async def on_ready():
    print(f"✅ Bot pokrenut kao {bot.user} ({bot.user.id})")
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
        kaladont.handle_message(message),
        brojanje.handle_message(message),
    )
    await bot.process_commands(message)


# ─── KALADONT ─────────────────────────────────────────────────────────────────

kaladont_group = app_commands.Group(name="kaladont", description="🎮 Kaladont igra - lanac riječi")


@kaladont_group.command(name="start", description="Pokreni kaladont igru")
@app_commands.describe(rijec="Početna riječ")
async def kaladont_start(interaction: discord.Interaction, rijec: str):
    channel_id = str(interaction.channel_id)
    if store.get_kaladont(channel_id):
        await interaction.response.send_message(
            embed=discord.Embed(
                description="❌ Kaladont igra je već aktivna! Završi je prvo.",
                color=0xE74C3C,
            ),
            ephemeral=True,
        )
        return

    rijec = rijec.strip()
    if len(rijec) < 2:
        await interaction.response.send_message("Riječ mora imati najmanje 2 slova!", ephemeral=True)
        return

    word = rijec.upper()
    store.set_kaladont(channel_id, {
        "last_word": word,
        "last_user_id": interaction.user.id,
        "chain": 1,
    })

    name = interaction.user.display_name
    embed = kaladont.active_embed(word, name, 1)
    view = kaladont.KaladontView()
    await interaction.response.send_message(embed=embed, view=view)


@kaladont_group.command(name="stop", description="Završi aktivnu kaladont igru")
async def kaladont_stop(interaction: discord.Interaction):
    embed = kaladont.end_embed(interaction.channel_id)
    await interaction.response.send_message(embed=embed)


bot.tree.add_command(kaladont_group)


# ─── BROJANJE ─────────────────────────────────────────────────────────────────

brojanje_group = app_commands.Group(name="brojanje", description="🔢 Sistem brojanja")


@brojanje_group.command(name="enable", description="Uključi brojanje u ovom kanalu")
async def brojanje_enable(interaction: discord.Interaction):
    channel_id = str(interaction.channel_id)
    state = store.get_brojanje(channel_id)
    state["enabled"] = True
    store.set_brojanje(channel_id, state)
    await interaction.response.send_message(
        embed=discord.Embed(
            title="🔢 Brojanje uključeno!",
            description=(
                "Brojanje je sada aktivno u ovom kanalu. Počnite od **1**!\n\n"
                "• Pisati sledeći broj u nizu\n"
                "• Isti korisnik ne može pisati dva puta zaredom\n"
                "• Pogrešan broj resetuje brojač!"
            ),
            color=0x2ECC71,
        )
    )


@brojanje_group.command(name="disable", description="Isključi brojanje u ovom kanalu")
async def brojanje_disable(interaction: discord.Interaction):
    channel_id = str(interaction.channel_id)
    state = store.get_brojanje(channel_id)
    state["enabled"] = False
    store.set_brojanje(channel_id, state)
    await interaction.response.send_message(
        embed=discord.Embed(
            title="🔢 Brojanje isključeno",
            description="Brojanje je isključeno u ovom kanalu.",
            color=0xE74C3C,
        )
    )


@brojanje_group.command(name="reset", description="Resetuj brojanje na 0")
async def brojanje_reset(interaction: discord.Interaction):
    channel_id = str(interaction.channel_id)
    store.set_brojanje(channel_id, {"enabled": True, "count": 0, "last_user_id": None})
    await interaction.response.send_message(
        embed=discord.Embed(
            title="🔢 Brojanje resetovano!",
            description="Brojanje je resetovano na **0**. Počnite ponovo od **1**!",
            color=0xF39C12,
        )
    )


@brojanje_group.command(name="status", description="Pogledaj status brojanja")
async def brojanje_status(interaction: discord.Interaction):
    state = store.get_brojanje(str(interaction.channel_id))
    embed = discord.Embed(title="🔢 Status brojanja", color=0x3498DB)
    embed.add_field(name="Status", value="✅ Aktivno" if state["enabled"] else "❌ Neaktivno", inline=True)
    embed.add_field(name="Trenutni broj", value=f"**{state['count']}**", inline=True)
    embed.add_field(name="Sljedeći", value=f"**{state['count'] + 1}**", inline=True)
    await interaction.response.send_message(embed=embed)


bot.tree.add_command(brojanje_group)


# ─── PECANJE ──────────────────────────────────────────────────────────────────

@bot.tree.command(name="pecaj", description="🎣 Baci udicu i uhvati ribu!")
async def cmd_pecaj(interaction: discord.Interaction):
    await interaction.response.defer()
    cast_embed = discord.Embed(
        title="🎣 Pecanje",
        description="🎣 Bacio/la si štap u vodu... Čekaj...",
        color=0x3498DB,
    )
    await interaction.followup.send(embed=cast_embed)
    await asyncio.sleep(2)

    user_id = str(interaction.user.id)
    display_name = interaction.user.display_name
    result = pecanje.fish(user_id)
    embed = pecanje.build_result_embed(display_name, result)

    msg = await interaction.original_response()
    await msg.edit(embed=embed)


@bot.tree.command(name="inventar", description="🎒 Pogledaj tvoj ribolovni inventar")
async def cmd_inventar(interaction: discord.Interaction):
    embed = pecanje.build_inventory_embed(str(interaction.user.id), interaction.user.display_name)
    await interaction.response.send_message(embed=embed)


# ─── ECONOMY ──────────────────────────────────────────────────────────────────

@bot.tree.command(name="balans", description="🔥 Pogledaj tvoj balans novca")
@app_commands.describe(korisnik="Korisnik čiji balans gledaš")
async def cmd_balans(interaction: discord.Interaction, korisnik: discord.User = None):
    target = korisnik or interaction.user
    bal = store.get_balance(str(target.id))
    embed = discord.Embed(
        title="🔥 Balans",
        description=f"💰 **{target.display_name}** ima **{bal:,} 🔥**",
        color=0xF1C40F,
    )
    embed.set_thumbnail(url=target.display_avatar.url)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="daj", description="🎁 Pošalji novac drugom korisniku")
@app_commands.describe(korisnik="Primatelj", iznos="Iznos za slanje")
async def cmd_daj(interaction: discord.Interaction, korisnik: discord.User, iznos: int):
    if korisnik.id == interaction.user.id:
        await interaction.response.send_message("Ne možeš sam/a sebi slati novac!", ephemeral=True)
        return
    if korisnik.bot:
        await interaction.response.send_message("Ne možeš slati novac botu!", ephemeral=True)
        return
    if iznos <= 0:
        await interaction.response.send_message("Iznos mora biti veći od 0!", ephemeral=True)
        return

    my_bal = store.get_balance(str(interaction.user.id))
    if my_bal < iznos:
        await interaction.response.send_message(
            embed=discord.Embed(
                description=f"❌ Nemaš dovoljno! Tvoj balans: **{my_bal:,} 🔥**",
                color=0xE74C3C,
            ),
            ephemeral=True,
        )
        return

    store.add_balance(str(interaction.user.id), -iznos)
    store.add_balance(str(korisnik.id), iznos)

    embed = discord.Embed(
        title="🎁 Transfer novca",
        description=f"**{interaction.user.display_name}** je poslao/la **{iznos:,} 🔥** korisniku {korisnik.mention}!",
        color=0x2ECC71,
    )
    embed.add_field(name="Tvoj novi balans", value=f"{store.get_balance(str(interaction.user.id)):,} 🔥", inline=True)
    embed.add_field(name=f"Balans od {korisnik.display_name}", value=f"{store.get_balance(str(korisnik.id)):,} 🔥", inline=True)
    await interaction.response.send_message(embed=embed)


# ─── SLOTS ────────────────────────────────────────────────────────────────────

@bot.tree.command(name="slots", description="🎰 Zavrti slot mašinu!")
@app_commands.describe(ulog="Iznos uloga")
async def cmd_slots(interaction: discord.Interaction, ulog: int):
    user_id = str(interaction.user.id)
    display_name = interaction.user.display_name
    avatar_url = str(interaction.user.display_avatar.url)
    balance = store.get_balance(user_id)

    spin_e = slots.spin_embed(display_name, avatar_url, ulog, balance)
    await interaction.response.send_message(embed=spin_e)
    await asyncio.sleep(1.5)

    result = slots.play(user_id, ulog)
    if "error" in result:
        err_e = discord.Embed(description=f"❌ {result['error']}", color=0xE74C3C)
        msg = await interaction.original_response()
        await msg.edit(embed=err_e)
        return

    res_e = slots.result_embed(display_name, avatar_url, ulog, result)
    msg = await interaction.original_response()
    await msg.edit(embed=res_e)


# ─── BRAK ─────────────────────────────────────────────────────────────────────

@bot.tree.command(name="udaj-se", description="💍 Predloži brak korisniku")
@app_commands.describe(korisnik="Kome predlažeš brak")
async def cmd_udaj(interaction: discord.Interaction, korisnik: discord.User):
    if korisnik.id == interaction.user.id:
        await interaction.response.send_message("Ne možeš se udati/oženiti sam/a sa sobom!", ephemeral=True)
        return
    if korisnik.bot:
        await interaction.response.send_message("Ne možeš se udati/oženiti za bota!", ephemeral=True)
        return

    my_m = store.get_marriage(str(interaction.user.id))
    their_m = store.get_marriage(str(korisnik.id))
    if my_m or their_m:
        await interaction.response.send_message(
            embed=discord.Embed(
                description="❌ Ti ili odabrani korisnik ste već u braku!",
                color=0xE74C3C,
            ),
            ephemeral=True,
        )
        return

    embed = brak.proposal_embed(interaction.user, korisnik)
    view = brak.ProposalView(interaction.user.id, korisnik.id)
    await interaction.response.send_message(content=korisnik.mention, embed=embed, view=view)


@bot.tree.command(name="razvod", description="💔 Razvedi se od svog partnera/ice")
async def cmd_razvod(interaction: discord.Interaction):
    m = store.get_marriage(str(interaction.user.id))
    if not m:
        await interaction.response.send_message(
            embed=discord.Embed(description="❌ Nisi u braku!", color=0xE74C3C),
            ephemeral=True,
        )
        return
    partner_id = m["partner_id"]
    partner = None
    try:
        partner = await bot.fetch_user(int(partner_id))
    except Exception:
        pass
    store.remove_marriage(str(interaction.user.id))
    embed = brak.divorce_embed(interaction.user, partner, partner_id)
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="partner", description="❤️ Pogledaj bračni status")
@app_commands.describe(korisnik="Korisnik čiji status gledaš")
async def cmd_partner(interaction: discord.Interaction, korisnik: discord.User = None):
    target = korisnik or interaction.user
    m = store.get_marriage(str(target.id))
    partner = None
    since = 0.0
    if m:
        since = m["since"]
        try:
            partner = await bot.fetch_user(int(m["partner_id"]))
        except Exception:
            pass
    embed = brak.status_embed(target, partner, since)
    await interaction.response.send_message(embed=embed)


# ─── Run ──────────────────────────────────────────────────────────────────────

token = os.getenv("DISCORD_TOKEN")
if not token:
    raise RuntimeError("DISCORD_TOKEN nije postavljen! Dodaj ga u environment varijable.")

bot.run(token)
