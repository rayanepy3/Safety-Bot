"""Safety Bot v2 : le lien entre Discord et commandes.py."""
import logging
import os
import time
from datetime import datetime, timezone

import aiohttp
import discord
from discord import app_commands
from dotenv import load_dotenv

from commandes import COMMANDES
from journal import noter
from openf1 import ErreurApi, OpenF1

logger = logging.getLogger("F1Bot")


class F1Bot(discord.Client):
    def __init__(self):
        # Le bot n'utilise que des commandes slash : il n'a pas besoin de lire les messages.
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)
        self.session = None
        self.api = None

    async def setup_hook(self):
        self.session = aiohttp.ClientSession()
        self.api = OpenF1(self.session)
        await self.tree.sync()
        logger.info("Commandes synchronisées")

    async def close(self):
        if self.session:
            await self.session.close()
        await super().close()


bot = F1Bot()


@bot.event
async def on_ready():
    logger.info("Bot connecté : %s", bot.user.name)
    await bot.change_presence(activity=discord.Game(name="/f1 help"))


def erreur(message):
    return discord.Embed(title="❌ Erreur", description=message, color=0xFF0000)


async def repondre(api, commande):
    """Lance la commande, la note dans le journal et renvoie toujours un embed."""
    debut = time.perf_counter()
    ok = False
    try:
        embed = await COMMANDES[commande][2](api, datetime.now(timezone.utc))
        ok = True
    except ErreurApi as e:
        logger.warning("%s : %s", commande, e)
        embed = erreur(str(e))
    except Exception:
        logger.exception("Erreur dans la commande %s", commande)
        embed = erreur("Le bot a rencontré un problème.")
    noter(commande, ok, (time.perf_counter() - debut) * 1000)
    return embed


@bot.tree.command(name="f1", description="Commandes F1")
@app_commands.describe(commande="Choisis une commande")
@app_commands.choices(commande=[app_commands.Choice(name=nom, value=valeur)
                                for valeur, (nom, _, _) in COMMANDES.items()])
async def f1(interaction: discord.Interaction, commande: str):
    await interaction.response.defer()  # Discord exige une réponse en 3 secondes
    await interaction.followup.send(embed=await repondre(bot.api, commande))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    load_dotenv()
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise SystemExit("DISCORD_TOKEN introuvable. Copie .env.example en .env et mets ton token.")
    bot.run(token, log_handler=None)
