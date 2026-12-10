"""Point d'entree du programme : python main.py

Ce fichier ne fait qu'enchainer les etapes et afficher le bilan.
Tout le travail est fait dans le paquet traitement/.
"""

from traitement import lecture
from traitement import enrichissement, analyse, export

FICHIER = "donnees.csv"


def afficher_exploration(infos):
    """Etape 1 : forme, colonnes, types et valeurs manquantes."""
    print("=" * 60)
    print("ETAPE 1 - EXPLORATION DU FICHIER BRUT")
    print("=" * 60)
    print(f"Forme : {infos['forme'][0]} lignes x {infos['forme'][1]} colonnes")
    for colonne in infos["colonnes"]:
        print(f"  {colonne:15} type={infos['types'][colonne]:7} "
              f"manquantes={infos['manquantes'][colonne]}")
    print("Colonnes qui devraient etre numeriques et ne le sont pas :",
          ", ".join(infos["colonnes_a_convertir"]))


def afficher_nettoyage(lues, retenues, rejets):
    """Etape 2 : lignes lues, retenues, rejetees par motif, taux de rejet."""
    rejetees = lues - retenues
    print()
    print("=" * 60)
    print("ETAPE 2 - NETTOYAGE")
    print("=" * 60)
    print(f"Lignes lues     : {lues}")
    print(f"Lignes retenues : {retenues}")
    print(f"Lignes rejetees : {rejetees} "
          f"(taux de rejet : {rejetees / lues * 100:.1f} %)")
    for motif, nombre in rejets.items():
        print(f"  - {motif:25} {nombre}")


def afficher_resultats(resultats, top5, appels, points):
    """Etapes 3 et 4 : API, analyses et classement."""
    print()
    print("=" * 60)
    print("ETAPE 3 - API OPEN-METEO")
    print("=" * 60)
    print(f"{points} points distincts -> {appels} appels a l'API "
          f"(un seul appel par point)")
    print(f"Periode : {resultats['periode']['debut']} -> "
          f"{resultats['periode']['fin']}")

    print()
    print("=" * 60)
    print("ETAPE 4 - ANALYSE")
    print("=" * 60)
    print("Moyenne des 3 polluants par type (decroissant) :")
    for type_etab, valeurs in resultats["moyenne_par_type"].items():
        print(f"  {type_etab:20} {valeurs['moyenne_3_polluants']:6.2f} µg/m³")
    print(f"Heures avec PM2,5 > {analyse.SEUIL_PM25} µg/m³ "
          f"(tous points) : {resultats['heures_depassement_pm25']}")
    print(f"PM2,5 maximale atteinte : {resultats['pm25_maximum']} µg/m³")
    print(f"Eleves dans un etablissement avec au moins un depassement : "
          f"{resultats['eleves_concernes']} "
          f"({resultats['etablissements_concernes']} etablissements)")

    print()
    print("CLASSEMENT - 5 etablissements a la PM2,5 moyenne la plus haute")
    for rang, ligne in enumerate(top5.to_dict("records"), start=1):
        print(f"  {rang}. {ligne['etablissement']} ({ligne['ville']}) : "
              f"{ligne['pm2_5_moy']} µg/m³, "
              f"{ligne['heures_pm25_sup_15']} h au-dessus du seuil")


def afficher_complements(resultats, surveiller):
    """Niveaux de qualite de l'air, villes et moments les plus pollues."""
    print()
    print("NIVEAU DE L'AIR (PM2,5 moyenne : Bon < 5, Moyen 5 a 15, Mauvais >= 15)")
    for nom, valeurs in resultats["repartition_niveaux"].items():
        print(f"  {nom:10} {valeurs['nb_etablissements']:3} etablissements, "
              f"{valeurs['eleves']:6} eleves")
    print("Etablissements 'Mauvais' accueillant le plus d'eleves :")
    for ligne in surveiller.to_dict("records"):
        print(f"  - {ligne['etablissement']} ({ligne['ville']}) : "
              f"{ligne['effectif']} eleves, {ligne['pm2_5_moy']} µg/m³")

    print()
    print("VILLES - 3 villes a la PM2,5 moyenne la plus haute")
    for ville, valeurs in list(resultats["par_ville"].items())[:3]:
        print(f"  {ville:15} {valeurs['pm2_5_moyenne']:6.2f} µg/m³, "
              f"{valeurs['part_exposes_pct']:.0f} % des eleves exposes")
    heure = resultats["heure_de_pointe"]
    jour = resultats["jour_le_plus_pollue"]
    if heure["heure"] is not None:
        print(f"Heure de pointe de la PM2,5 : {heure['heure']} h "
              f"({heure['pm2_5']} µg/m³ en moyenne)")
        print(f"Jour le plus pollue : {jour['date']} "
              f"({jour['pm2_5']} µg/m³ en moyenne)")


def main():
    # Etape 1 : lire et explorer
    brutes = lecture.charger_csv(FICHIER)
    afficher_exploration(lecture.explorer(brutes))

    # Etape 2 : nettoyer
    valides, rejets = lecture.nettoyer(brutes)
    afficher_nettoyage(len(brutes), len(valides), rejets)

    # Etape 3 : enrichir, un seul appel par point distinct
    points = enrichissement.points_distincts(valides)
    cache, appels = enrichissement.interroger_points(points)
    sans_reponse = sum(1 for h in cache.values() if h is None)
    if sans_reponse > 0:
        print(f"\nAttention : {sans_reponse} point(s) sans reponse de l'API, "
              f"colonnes laissees vides.")

    # Etape 4 : analyser
    enrichies = analyse.lignes_enrichies(valides, cache)
    etablissements = analyse.par_etablissement(enrichies)
    etablissements = analyse.ajouter_niveaux(etablissements)
    moyennes_type = analyse.moyenne_par_type(etablissements)
    resume_type = analyse.resume_par_type(etablissements)
    heures, maximum = analyse.depassements(cache)
    eleves, nb_concernes = analyse.eleves_concernes(etablissements)
    top5 = analyse.classement(etablissements)
    debut, fin = analyse.periode(cache)
    surveiller = analyse.a_surveiller(etablissements)
    heure, pm25_heure = analyse.heure_de_pointe(cache)
    jour, pm25_jour = analyse.jour_le_plus_pollue(cache)

    resultats = {
        "periode": {"debut": debut, "fin": fin},
        "seuil_pm25": analyse.SEUIL_PM25,
        "heures_depassement_pm25": heures,
        "pm25_maximum": maximum,
        "eleves_concernes": eleves,
        "etablissements_concernes": nb_concernes,
        "moyenne_par_type": moyennes_type.to_dict("index"),
        "resume_par_type": resume_type.to_dict("index"),
        "classement_top5": top5.to_dict("records"),
        "repartition_niveaux": analyse.repartition_niveaux(etablissements).to_dict("index"),
        "a_surveiller": surveiller.to_dict("records"),
        "eleves_par_type_et_niveau":
            analyse.eleves_par_type_et_niveau(etablissements).to_dict("index"),
        "par_ville": analyse.resume_par_ville(etablissements).to_dict("index"),
        "heure_de_pointe": {"heure": heure, "pm2_5": pm25_heure},
        "jour_le_plus_pollue": {"date": jour, "pm2_5": pm25_jour},
        "par_etablissement": etablissements.to_dict("records"),
    }
    afficher_resultats(resultats, top5, appels, len(points))
    afficher_complements(resultats, surveiller)

    # Etape 5 : produire les sorties
    export.ecrire_csv(enrichies, "rapport.csv")
    export.ecrire_json({
        "source": FICHIER,
        "lignes_lues": len(brutes),
        "lignes_retenues": len(valides),
        "rejets": rejets,
        "appels_api": appels,
        "resultats": resultats,
    }, "rapport.json")
    image = export.creer_bilan(cache, moyennes_type, top5)

    print()
    print("Fichiers produits : rapport.csv, rapport.json"
          + (", " + image if image else " (bilan.png non cree : pas de donnees API)"))


if __name__ == "__main__":
    main()
