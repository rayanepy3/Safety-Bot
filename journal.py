"""Note chaque commande dans journal.jsonl, sans l'identité de la personne ni du serveur."""
import json
from datetime import datetime
from pathlib import Path

JOURNAL = Path(__file__).parent / "journal.jsonl"


def noter(commande, ok, duree_ms, fichier=None):
    ligne = {"date": datetime.now().isoformat(timespec="seconds"),
             "commande": commande, "ok": ok, "duree_ms": round(duree_ms)}
    with open(fichier or JOURNAL, "a", encoding="utf-8") as f:
        f.write(json.dumps(ligne, ensure_ascii=False) + "\n")
