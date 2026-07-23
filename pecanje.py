import discord
import store


async def handle_message(message: discord.Message) -> None:
    if message.author.bot or not message.guild:
        return

    channel_id = str(message.channel.id)
    state = store.get_brojanje(channel_id)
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
        store.set_brojanje(channel_id, {"enabled": True, "count": 0, "last_user_id": None})
        embed = discord.Embed(
            description=(
                f"❌ **{message.author.display_name}** je pogriješio/la! "
                f"Trebao/la je reći **{expected}**, a rekao/la je **{num}**.\n"
                f"Brojanje se resetuje na **0**!"
            ),
            color=0xE74C3C,
        )
        await message.channel.send(embed=embed)
        return

    if str(message.author.id) == state.get("last_user_id"):
        await message.add_reaction("⛔")
        return

    store.set_brojanje(channel_id, {
        "enabled": True,
        "count": num,
        "last_user_id": str(message.author.id),
    })
    await message.add_reaction("✅")

    embed = discord.Embed(
        description=f"✅ **#{num}** · sljedeći: **{num + 1}**\nBrojao/la: {message.author.display_name}",
        color=0x2ECC71,
    )
    await message.channel.send(embed=embed)
