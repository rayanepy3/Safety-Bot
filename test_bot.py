"""Tests sans Internet ni Discord : une fausse API répond à la place d'OpenF1.

Lancer : python -m pytest -q
"""
import asyncio
import json
import time
from datetime import datetime, timezone

import pytest

import bot
import journal
import openf1
from commandes import COMMANDES
from openf1 import ErreurApi, OpenF1
from tableau import fabriquer


@pytest.fixture(autouse=True)
def sans_pause(monkeypatch):
    monkeypatch.setattr(openf1, "PAUSE", 0)


def date(texte):
    return datetime.fromisoformat(texte).replace(tzinfo=timezone.utc)


def course(cle, jour, **plus):
    return {"session_key": cle, "meeting_key": cle, "location": "Ville", "country_name": "Pays",
            "date_start": f"{jour}T13:00:00+00:00", "date_end": f"{jour}T15:00:00+00:00", **plus}


REPONSES = {
    ("sessions", 2026): [course(1, "2026-03-08"), course(2, "2026-07-05"),
                         course(3, "2026-08-01", is_cancelled=True), course(4, "2026-12-06")],
    ("meetings", 2026): [{"meeting_key": 1, "meeting_name": "GP Un"},
                         {"meeting_key": 2, "meeting_name": "GP Deux"},
                         {"meeting_key": 3, "meeting_name": "GP Annulé"},
                         {"meeting_key": 4, "meeting_name": "GP Final"}],
    ("sessions", 2027): [course(5, "2027-03-14")],
    ("meetings", 2027): [{"meeting_key": 5, "meeting_name": "GP Futur"}],
    # Absente de la course 2, mais elle a marqué des points plus tôt dans la saison.
    ("drivers", 30): [{"driver_number": 30, "full_name": "Carla C", "session_key": 1}],
    ("drivers", 2): [{"driver_number": 10, "full_name": "Alice A", "team_name": "Rouge"},
                     {"driver_number": 20, "full_name": "Bob B", "team_name": "Bleu"}],
    ("championship_drivers", 2): [
        {"driver_number": 30, "position_current": 3, "points_current": 4.0},
        {"driver_number": 20, "position_current": 2, "points_current": 18.0},
        {"driver_number": 10, "position_current": 1, "points_current": 25.5}],
    ("championship_teams", 2): [{"team_name": "Rouge", "position_current": 1, "points_current": 25.0}],
    ("session_result", 2): [{"driver_number": 20, "position": None, "dnf": True},
                            {"driver_number": 10, "position": 1, "dnf": False}],
}


class FausseReponse:
    def __init__(self, status, donnees):
        self.status, self.donnees = status, donnees

    async def json(self):
        return self.donnees

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        pass


class FausseSession:
    """Imite aiohttp. Comme OpenF1, répond 404 quand la donnée n'existe pas."""
    def __init__(self, status=None):
        self.status, self.appels = status, 0

    def get(self, url, params, timeout):
        self.appels += 1
        if self.status:
            return FausseReponse(self.status, None)
        cle = (url.rsplit("/", 1)[1], next(iter(params.values())))
        donnees = REPONSES.get(cle)
        return FausseReponse(200 if donnees else 404, donnees)


def lancer(commande, quand, api=None):
    api = api or OpenF1(FausseSession())
    embed = asyncio.run(COMMANDES[commande][2](api, date(quand)))
    return f"{embed.title}\n{embed.description}"


def test_prochaine_course_le_jour_meme():
    # La v1 sautait la course du jour, car elle comparait avec minuit.
    texte = lancer("prochaine", "2026-07-05T08:00")
    assert "GP Deux" in texte and "Aujourd'hui" in texte


def test_prochaine_course_en_cours():
    assert "En cours" in lancer("prochaine", "2026-07-05T14:00")


def test_course_annulee_ignoree():
    assert "GP Final" in lancer("prochaine", "2026-07-20T08:00")
    assert "GP Annulé" not in lancer("calendrier", "2026-07-20T08:00")


def test_saison_finie_affiche_la_suivante():
    # La v1 restait bloquée sur 2025.
    texte = lancer("prochaine", "2026-12-24T12:00")
    assert "GP Futur" in texte and "80 jours" in texte
    assert "Calendrier 2027" in lancer("calendrier", "2026-12-24T12:00")


def test_resultats_de_la_derniere_course_terminee():
    # GP Final existe déjà dans l'API mais n'a pas encore eu lieu.
    texte = lancer("resultats", "2026-07-20T08:00")
    assert "GP Deux 2026" in texte and "🥇 **Alice A**" in texte and "Abandons : Bob B" in texte


def test_classement_trie_par_points():
    texte = lancer("classement", "2026-07-20T08:00")
    assert texte.index("1. **Alice A** : 25.5 pts") < texte.index("2. **Bob B** : 18 pts")
    assert "3. **Carla C** : 4 pts" in texte
    assert "1. **Rouge** : 25 pts" in lancer("equipes", "2026-07-20T08:00")


def test_debut_de_saison_utilise_l_annee_precedente():
    derniere = asyncio.run(OpenF1(FausseSession()).derniere_course(date("2027-01-10T08:00")))
    assert derniere.nom == "GP Final"


@pytest.mark.parametrize("commande", COMMANDES)
def test_chaque_commande_tient_dans_un_message_discord(commande):
    for quand in ("2026-01-05T08:00", "2026-07-20T08:00", "2026-12-24T12:00"):
        assert 0 < len(lancer(commande, quand)) < 4096


def test_le_cache_evite_les_appels_en_double():
    session = FausseSession()
    api = OpenF1(session)
    lancer("calendrier", "2026-07-20T08:00", api)
    avant = session.appels
    lancer("calendrier", "2026-07-20T08:00", api)
    assert session.appels == avant


def test_panne_de_l_api(tmp_path, monkeypatch):
    monkeypatch.setattr(journal, "JOURNAL", tmp_path / "journal.jsonl")
    api = OpenF1(FausseSession(status=500))
    with pytest.raises(ErreurApi):
        lancer("classement", "2026-07-20T08:00", api)
    embed = asyncio.run(bot.repondre(api, "classement"))
    assert "Erreur" in embed.title and "500" in embed.description
    ligne = json.loads(journal.JOURNAL.read_text(encoding="utf-8"))
    assert ligne["ok"] is False and set(ligne) == {"date", "commande", "ok", "duree_ms"}


def test_les_requetes_sont_espacees(monkeypatch):
    monkeypatch.setattr(openf1, "PAUSE", 0.05)
    api = OpenF1(FausseSession())

    async def trois_requetes():
        debut = time.monotonic()
        await asyncio.gather(*(api.lire("drivers", session_key=n) for n in range(3)))
        return time.monotonic() - debut

    assert asyncio.run(trois_requetes()) >= 0.1


def test_tableau():
    page = fabriquer([{"date": "2026-12-24T10:00:00", "commande": "<b>x</b>", "ok": True, "duree_ms": 200}])
    assert "200 ms" in page and "<b>x</b>" not in page
