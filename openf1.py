"""Accès à l'API OpenF1. Aucun code Discord ici."""
import asyncio
import time
from dataclasses import dataclass
from datetime import datetime

import aiohttp

URL = "https://api.openf1.org/v1"
# L'offre gratuite limite à 3 requêtes par seconde et 30 par minute.
PAUSE = 0.4  # secondes entre deux requêtes
DUREE_CACHE = 300  # secondes


class ErreurApi(Exception):
    """OpenF1 n'a pas répondu correctement. Le message est affiché sur Discord."""


@dataclass(frozen=True)
class Course:
    nom: str
    lieu: str
    debut: datetime
    fin: datetime
    session_key: int


class OpenF1:
    def __init__(self, session):
        self.session = session
        self.cache = {}
        self.file_attente = asyncio.Lock()
        self.derniere_requete = 0

    async def lire(self, endpoint, **params):
        """Renvoie une liste, vide si OpenF1 n'a pas la donnée. Lève ErreurApi en cas de panne."""
        cle = (endpoint, tuple(sorted(params.items())))
        if cle in self.cache and time.monotonic() - self.cache[cle][0] < DUREE_CACHE:
            return self.cache[cle][1]
        async with self.file_attente:  # une requête à la fois, espacées de PAUSE
            await asyncio.sleep(max(0, self.derniere_requete + PAUSE - time.monotonic()))
            self.derniere_requete = time.monotonic()
        try:
            async with self.session.get(f"{URL}/{endpoint}", params=params,
                                        timeout=aiohttp.ClientTimeout(total=15)) as reponse:
                if reponse.status == 404:
                    donnees = []
                elif reponse.status == 200:
                    donnees = await reponse.json()
                elif reponse.status == 401:
                    raise ErreurApi("OpenF1 réserve ses données aux abonnés pendant une séance. "
                                    "Réessaie après la course.")
                elif reponse.status == 429:
                    raise ErreurApi("Trop de demandes en même temps. Réessaie dans une minute.")
                else:
                    raise ErreurApi(f"OpenF1 a répondu avec l'erreur {reponse.status}. "
                                    "Réessaie dans quelques minutes.")
        except (aiohttp.ClientError, TimeoutError, ValueError) as e:
            raise ErreurApi("OpenF1 ne répond pas. Réessaie dans quelques minutes.") from e
        self.cache[cle] = (time.monotonic(), donnees)
        return donnees

    async def courses(self, annee):
        """Les courses d'une saison, dans l'ordre, sans celles qui sont annulées."""
        sessions = await self.lire("sessions", year=annee, session_name="Race")
        # Le nom du Grand Prix n'est pas dans "sessions" : il faut le chercher dans "meetings".
        noms = {m["meeting_key"]: m["meeting_name"]
                for m in await self.lire("meetings", year=annee)}
        return sorted((Course(nom=noms.get(s["meeting_key"], s["country_name"]),
                              lieu=f"{s['location']}, {s['country_name']}",
                              debut=datetime.fromisoformat(s["date_start"]),
                              fin=datetime.fromisoformat(s["date_end"]),
                              session_key=s["session_key"])
                       for s in sessions if not s.get("is_cancelled")), key=lambda c: c.debut)

    async def derniere_course(self, maintenant):
        """La dernière course terminée, même si c'était la saison d'avant."""
        for annee in (maintenant.year, maintenant.year - 1):
            finies = [c for c in await self.courses(annee) if c.fin <= maintenant]
            if finies:
                return finies[-1]
        return None

    async def pilotes(self, course, numeros=()):
        """Les pilotes d'une course, par numéro. Complète avec ceux de "numeros" qui n'y étaient pas."""
        pilotes = {d["driver_number"]: d
                   for d in await self.lire("drivers", session_key=course.session_key)}
        for numero in set(numeros) - set(pilotes):
            # Remplacé en cours de saison : on prend sa dernière apparition.
            passages = await self.lire("drivers", driver_number=numero)
            if passages:
                pilotes[numero] = max(passages, key=lambda d: d["session_key"])
        return pilotes

    async def saison_a_afficher(self, maintenant):
        """La saison en cours, ou la suivante si elle est finie et déjà connue."""
        courses = await self.courses(maintenant.year)
        if not courses or courses[-1].fin <= maintenant:
            suivante = await self.courses(maintenant.year + 1)
            if suivante:
                return maintenant.year + 1, suivante
        return maintenant.year, courses
