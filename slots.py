import time
import discord
import store


class ProposalView(discord.ui.View):
    def __init__(self, from_id: int, to_id: int):
        super().__init__(timeout=60)
        self.from_id = from_id
        self.to_id = to_id

    @discord.ui.button(label="💒 Prihvatam!", style=discord.ButtonStyle.success)
    async def accept(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.to_id:
            await interaction.response.send_message("Ovaj prijedlog nije za tebe!", ephemeral=True)
            return
        store.set_marriage(str(self.from_id), str(self.to_id), time.time())
        from_user = await interaction.client.fetch_user(self.from_id)
        embed = discord.Embed(
            title="💒 Vjenčanje!",
            description=(
                f"🎊 Čestitamo! {from_user.mention} i {interaction.user.mention} "
                f"su sada **zvanično u braku**! 💕\n\nNeka vam je sretno! 🥂"
            ),
            color=0xFF69B4,
        )
        self.stop()
        await interaction.response.edit_message(embed=embed, view=None)

    @discord.ui.button(label="💔 Odbijam", style=discord.ButtonStyle.danger)
    async def decline(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.to_id:
            await interaction.response.send_message("Ovaj prijedlog nije za tebe!", ephemeral=True)
            return
        embed = discord.Embed(
            description=f"💔 {interaction.user.mention} je odbio/la prijedlog za brak.",
            color=0xE74C3C,
        )
        self.stop()
        await interaction.response.edit_message(embed=embed, view=None)


def proposal_embed(from_user: discord.User, to_user: discord.User) -> discord.Embed:
    return discord.Embed(
        title="💍 Prijedlog za brak!",
        description=(
            f"{from_user.mention} se želi udati/oženiti za {to_user.mention}!\n\n"
            f"{to_user.mention}, prihvataš li ovaj prijedlog za brak? 💕"
        ),
        color=0xFF69B4,
    )


def status_embed(user: discord.User, partner: discord.User | None, since: float) -> discord.Embed:
    if partner is None:
        return discord.Embed(
            title="💍 Bračni status",
            description=f"{user.mention} nije u braku. Koristi `/udaj-se @korisnik` da predložiš brak! 💕",
            color=0x95A5A6,
        )
    import datetime
    since_dt = datetime.datetime.fromtimestamp(since)
    days = (datetime.datetime.now() - since_dt).days
    embed = discord.Embed(title="💍 Bračni status", color=0xFF69B4)
    embed.add_field(name="❤️ U braku sa", value=partner.mention, inline=True)
    embed.add_field(name="📅 Od", value=since_dt.strftime("%d.%m.%Y"), inline=True)
    embed.add_field(name="⏳ Trajanje", value=f"{days} dana", inline=True)
    return embed


def divorce_embed(user: discord.User, partner: discord.User | None, partner_id: str) -> discord.Embed:
    p_str = partner.mention if partner else f"<@{partner_id}>"
    return discord.Embed(
        title="💔 Razvod",
        description=f"{user.mention} i {p_str} su se razveli. 😢",
        color=0xE74C3C,
    )
