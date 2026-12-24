# Safety Bot

🏎️ Un bot Discord qui donne le calendrier, les résultats et les classements de la Formule 1. Son nom vient de la *safety car*.

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)
![Discord.py](https://img.shields.io/badge/Discord.py-Bot-5865F2?logo=discord&logoColor=white)
![Tests](https://github.com/rayanepy3/Safety-Bot/actions/workflows/tests.yml/badge.svg)

## Commandes

Tape `/f1` dans Discord, puis choisis :

| Choix | Ce que le bot répond |
|---|---|
| Prochaine Course | Où et quand, à l'heure de la personne qui lit |
| Calendrier | Toutes les courses de la saison et leur état |
| Derniers Résultats | Le top 10 et les abandons |
| Classement Pilotes / Équipes | Les points du championnat |
| Pilotes | Les pilotes de la dernière course, par équipe |
| Aide | La liste des commandes |

## Installer

Il faut Python 3.11 ou plus récent.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # Windows : copy .env.example .env
```

Mets ton token Discord dans `.env`, puis lance `python bot.py`. Tu dois voir `Bot connecté` dans le terminal.

Le token donne le contrôle du bot. Il reste dans `.env`, que Git ignore. S'il est publié un jour, régénère-le tout de suite dans le [portail développeur Discord](https://discord.com/developers/applications).

## Comment c'est rangé

| Fichier | Rôle |
|---|---|
| `bot.py` | Parle avec Discord et gère les erreurs |
| `commandes.py` | Une fonction par commande |
| `openf1.py` | Va chercher les données et les garde 5 minutes |
| `journal.py`, `tableau.py` | Notent l'utilisation du bot et en font une page web |
| `test_bot.py` | Les tests |

Discord est séparé du reste pour pouvoir tester les commandes sans token ni Internet.

## Tester

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

GitHub lance les mêmes tests à chaque pull request.

## Tableau de bord

```bash
python tableau.py exemples/journal.jsonl   # démonstration, données inventées
python tableau.py                          # ton vrai journal
```

Ouvre ensuite `tableau.html`. Le journal garde la commande, l'heure, la durée et le succès. Il ne garde ni le nom des personnes ni celui du serveur.

## Limites

- Les données viennent d'[OpenF1](https://openf1.org), un projet indépendant de la Formule 1. L'accès gratuit ne couvre pas le direct.
- Le calendrier de la saison suivante apparaît dès qu'OpenF1 le publie. Ses dates peuvent encore changer.
