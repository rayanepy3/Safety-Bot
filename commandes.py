"""Une fonction par choix de /f1. Chacune reçoit l'API et l'heure, et renvoie un embed.

L'heure est un paramètre pour que les tests puissent se placer à n'importe quelle date.
"""
import discord

ROUGE, OR, BLEU, VERT = 0xFF1801, 0xFFD700, 0x0090FF, 0x00D2BE
MEDAILLES = {1: "🥇", 2: "🥈", 3: "🥉"}


def fiche(titre, lignes, couleur, pied="Données : OpenF1"):
    embed = discord.Embed(title=titre, description="\n".join(lignes), color=couleur)
    return embed.set_footer(text=pied)


def date_course(course, style="d"):
    # Discord affiche ce code dans le fuseau horaire de la personne qui lit.
    return f"<t:{int(course.debut.timestamp())}:{style}>"


def nom_pilote(pilotes, numero):
    return pilotes.get(numero, {}).get("full_name") or f"Pilote n° {numero}"


async def pilotes(api, maintenant):
    course = await api.derniere_course(maintenant)
    liste = await api.pilotes(course) if course else {}
    if not liste:
        return fiche("🏎️ Pilotes", ["Aucune liste disponible pour le moment."], BLEU)
    equipes = {}
    for d in liste.values():
        equipes.setdefault(d.get("team_name") or "Sans équipe", []).append(
            f"{d['full_name']} (n° {d['driver_number']})")
    return fiche(f"🏎️ Pilotes au départ : {course.nom} {course.debut.year}",
                 [f"**{e}** : {', '.join(p)}" for e, p in sorted(equipes.items())], BLEU)


async def calendrier(api, maintenant):
    annee, courses = await api.saison_a_afficher(maintenant)
    if not courses:
        return fiche(f"📅 Calendrier {annee}", ["Calendrier pas encore disponible."], ROUGE)
    lignes = []
    for i, c in enumerate(courses, 1):
        etat = "✅" if c.fin <= maintenant else "🔴" if c.debut <= maintenant else "⏳"
        lignes.append(f"{etat} {i}. **{c.nom}**, {c.lieu} : {date_course(c)}")
    return fiche(f"📅 Calendrier {annee}", lignes, ROUGE,
                 "✅ terminée  🔴 en cours  ⏳ à venir | Données : OpenF1")


async def prochaine(api, maintenant):
    _, courses = await api.saison_a_afficher(maintenant)
    course = next((c for c in courses if c.fin > maintenant), None)
    if course is None:
        return fiche("⏭️ Prochaine course", ["Le prochain calendrier n'est pas encore connu."], BLEU)
    jours = (course.debut.date() - maintenant.date()).days
    if course.debut <= maintenant:
        quand = "🔴 En cours"
    else:
        quand = "Aujourd'hui" if jours == 0 else f"Dans {jours} jour{'s' if jours > 1 else ''}"
    return fiche(f"⏭️ {course.nom}", [f"📍 {course.lieu}", f"📅 {date_course(course, 'F')}",
                                      f"⏳ {quand}"], BLEU)


async def classement(api, maintenant):
    course = await api.derniere_course(maintenant)
    points = await api.lire("championship_drivers", session_key=course.session_key) if course else []
    if not points:
        return fiche("🏆 Classement pilotes", ["Classement pas encore publié."], OR)
    noms = await api.pilotes(course, [p["driver_number"] for p in points])
    return fiche(f"🏆 Classement pilotes après : {course.nom} {course.debut.year}",
                 [f"{p['position_current']}. **{nom_pilote(noms, p['driver_number'])}** : "
                  f"{p['points_current']:g} pts"
                  for p in sorted(points, key=lambda p: p["position_current"])], OR)


async def equipes(api, maintenant):
    course = await api.derniere_course(maintenant)
    points = await api.lire("championship_teams", session_key=course.session_key) if course else []
    if not points:
        return fiche("🏭 Classement équipes", ["Classement pas encore publié."], VERT)
    return fiche(f"🏭 Classement équipes après : {course.nom} {course.debut.year}",
                 [f"{p['position_current']}. **{p['team_name']}** : {p['points_current']:g} pts"
                  for p in sorted(points, key=lambda p: p["position_current"])], VERT)


async def resultats(api, maintenant):
    course = await api.derniere_course(maintenant)
    arrivee = await api.lire("session_result", session_key=course.session_key) if course else []
    if not arrivee:
        return fiche("🏁 Derniers résultats", ["Résultats pas encore publiés."], ROUGE)
    noms = await api.pilotes(course)
    classes = sorted((r for r in arrivee if r.get("position")), key=lambda r: r["position"])
    lignes = [f"{MEDAILLES.get(r['position'], str(r['position']) + '.')} "
              f"**{nom_pilote(noms, r['driver_number'])}**" for r in classes[:10]]
    abandons = [nom_pilote(noms, r["driver_number"]) for r in arrivee if r.get("dnf")]
    if abandons:
        lignes.append(f"\nAbandons : {', '.join(abandons)}")
    return fiche(f"🏁 {course.nom} {course.debut.year}", lignes, ROUGE)


async def aide(api, maintenant):
    return fiche("❓ Aide", [f"**{nom}** : {description}"
                            for nom, description, _ in COMMANDES.values()], ROUGE)


# Ajouter une commande = écrire sa fonction au-dessus, puis l'ajouter ici.
COMMANDES = {
    "pilotes": ("🏎️ Pilotes", "les pilotes de la dernière course, par équipe", pilotes),
    "calendrier": ("📅 Calendrier", "toutes les courses de la saison", calendrier),
    "classement": ("🏆 Classement Pilotes", "les points des pilotes", classement),
    "equipes": ("🏭 Classement Équipes", "les points des équipes", equipes),
    "prochaine": ("⏭️ Prochaine Course", "où et quand", prochaine),
    "resultats": ("🏁 Derniers Résultats", "le top 10 de la dernière course", resultats),
    "help": ("❓ Aide", "ce message", aide),
}
