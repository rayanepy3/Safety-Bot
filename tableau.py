"""Fabrique tableau.html à partir du journal. Usage : python tableau.py [journal.jsonl]"""
import html
import json
import sys
from collections import Counter
from pathlib import Path
from statistics import median

from journal import JOURNAL

SORTIE = Path(__file__).parent / "tableau.html"

PAGE = """<!doctype html><html lang="fr"><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><title>Safety Bot</title>
<style>
:root{{color-scheme:light dark;--fond:light-dark(#fff,#191919);--texte:light-dark(#191919,#efefef);
--gris:light-dark(#666,#9c9c9c);--trait:light-dark(#e4e4e4,#333);--barre:light-dark(#257de0,#338ced)}}
body{{font:16px/1.5 system-ui,sans-serif;background:var(--fond);color:var(--texte);max-width:46rem;
margin:2rem auto;padding:0 1rem}}
h1{{font-size:1.5rem;margin:0}} h2{{font-size:1.05rem;margin:2.2rem 0 .6rem}}
.note{{color:var(--gris)}} .exemple{{border:1px solid var(--trait);padding:.5rem .8rem;margin:1rem 0}}
.chiffres{{display:flex;gap:2.5rem;flex-wrap:wrap;margin-top:1.5rem}}
.chiffres b{{display:block;font-size:2rem;line-height:1.1}}
table{{width:100%;border-collapse:collapse}} td{{padding:.35rem .5rem .35rem 0;
border-bottom:1px solid var(--trait)}}
td.n{{text-align:right;font-variant-numeric:tabular-nums;width:3rem}} td.b{{width:45%}}
.b i{{display:block;height:12px;background:var(--barre);border-radius:0 4px 4px 0}}
</style>
<h1>Safety Bot</h1><p class="note">Du {debut} au {fin}. Aucun nom d'utilisateur n'est gardé.</p>
{avertissement}
<div class="chiffres"><div><b>{total}</b>commandes</div><div><b>{erreurs}</b>erreurs</div>
<div><b>{duree} ms</b>temps de réponse médian</div></div>
<h2>Commandes les plus utilisées</h2><table>{commandes}</table>
<h2>Erreurs par commande</h2><table>{pannes}</table>
<h2>Commandes par jour</h2><table>{jours}</table></html>
"""


def barres(paires):
    maxi = max((n for _, n in paires), default=1)
    return "".join(
        f'<tr><td>{html.escape(nom)}</td><td class="b"><i style="width:{100 * n / maxi:.0f}%"></i></td>'
        f'<td class="n">{n}</td></tr>' for nom, n in paires) or "<tr><td>Aucune.</td></tr>"


def fabriquer(lignes, exemple=False):
    jours = Counter(x["date"][:10] for x in lignes)
    pannes = Counter(x["commande"] for x in lignes if not x["ok"])
    return PAGE.format(
        debut=min(jours), fin=max(jours), total=len(lignes), erreurs=pannes.total(),
        duree=round(median(x["duree_ms"] for x in lignes)),
        avertissement='<p class="exemple">Données inventées, pour la démonstration.</p>' if exemple else "",
        commandes=barres(Counter(x["commande"] for x in lignes).most_common()),
        pannes=barres(pannes.most_common()), jours=barres(sorted(jours.items())))


def main():
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else JOURNAL
    if not source.exists():
        sys.exit(f"{source} n'existe pas. Lance le bot et utilise /f1 au moins une fois.")
    lignes = [json.loads(x) for x in source.read_text(encoding="utf-8").splitlines() if x]
    if not lignes:
        sys.exit("Le journal est vide.")
    SORTIE.write_text(fabriquer(lignes, "exemples" in source.parts), encoding="utf-8")
    print(f"Ouvre {SORTIE}")


if __name__ == "__main__":
    main()
