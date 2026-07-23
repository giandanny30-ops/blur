import discord
import store

REWARD = 10
PENGUIN_URL = "https://i.imgur.com/6WJ7aQP.png"


def required_start(word: str) -> str:
    return word[-2:].upper()


def active_embed(last_word: str, player_name: str, chain: int) -> discord.Embed:
    nxt = required_start(last_word)
    embed = discord.Embed(
        title="🎮✨  KALADONT",
        description="🔥🔥🔥🔥  **aktivna igra**  🔥🔥🔥🔥",
        color=0x9B59B6,
    )
    embed.set_thumbnail(url=PENGUIN_URL)
    embed.add_field(name="⚡ Zadnja riječ", value=f"`{last_word.upper()}`", inline=True)
    embed.add_field(name="🔊 Odigrao/la", value=player_name, inline=True)
    embed.add_field(name="🔥 Niz", value=f"**#{chain}**", inline=True)
    embed.add_field(name="▶ Sljedeća počinje sa", value=f"## {nxt}", inline=False)
    embed.set_footer(text="🎯 Pritisni dugme za kraj igre")
    return embed


def word_embed(word: str, player_name: str, chain: int) -> discord.Embed:
    nxt = required_start(word)
    embed = discord.Embed(
        description=f"⚡ **{word.upper()}** • 🔊 {player_name} • 🔥 **#{chain}**",
        color=0x9B59B6,
    )
    embed.add_field(name="▶ Sljedeća", value=f"`{nxt}`", inline=False)
    embed.set_footer(text="SQUAD Kaladont")
    return embed


def end_embed(channel_id: str) -> discord.Embed:
    game = store.delete_kaladont(str(channel_id))
    if game:
        desc = f"Igra završena! Dostignut niz: **#{game['chain']}** | Zadnja riječ: `{game['last_word']}`"
    else:
        desc = "Igra je završena!"
    return discord.Embed(title="🎮 KALADONT — Igra završena!", description=desc, color=0xE74C3C)


class KaladontView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="⚠ Pomoć", style=discord.ButtonStyle.secondary, custom_id="kaladont_help")
    async def help_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="🎮 Kaladont — Pomoć",
            description=(
                "**Kaladont** je igra lanca riječi!\n\n"
                "**Pravila:**\n"
                "• Svaka nova riječ mora počinjati sa **zadnja 2 slova** prethodne riječi\n"
                "• Isti igrač ne može igrati dva puta zaredom\n"
                "• Svaka ispravna riječ donosi **10 🔥**\n\n"
                "**Primjer:** LJETO → **TO**POLA → **LA**ĐICA → ..."
            ),
            color=0x9B59B6,
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="🔴 Završi igru", style=discord.ButtonStyle.danger, custom_id="kaladont_end")
    async def end_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = end_embed(interaction.channel_id)
        await interaction.response.edit_message(embed=embed, view=None)


async def handle_message(message: discord.Message) -> None:
    if message.author.bot or not message.guild:
        return
    channel_id = str(message.channel.id)
    game = store.get_kaladont(channel_id)
    if not game:
        return

    text = message.content.strip()
    if not text.replace("č","c").replace("ć","c").replace("š","s").replace("đ","d").replace("ž","z").isalpha():
        return
    if len(text) < 2:
        return

    word = text.upper()
    req = required_start(game["last_word"])

    if not word.startswith(req):
        await message.add_reaction("❌")
        return

    if message.author.id == game["last_user_id"]:
        await message.add_reaction("⛔")
        return

    chain = game["chain"] + 1
    store.set_kaladont(channel_id, {
        "last_word": word,
        "last_user_id": message.author.id,
        "chain": chain,
    })
    store.add_balance(str(message.author.id), REWARD)
    await message.add_reaction("✅")

    name = message.author.display_name
    embed = word_embed(word, name, chain)
    await message.channel.send(embed=embed)
