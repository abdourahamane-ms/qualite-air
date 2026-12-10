"""Point d'entree du programme : python main.py

Ce fichier ne fait qu'enchainer les etapes et afficher le bilan.
Tout le travail est fait dans le paquet traitement/.
"""

from traitement import lecture
from traitement import enrichissement, analyse, export, graphiques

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
    moyennes_type = analyse.moyenne_par_type(etablissements)
    resume_type = analyse.resume_par_type(etablissements)
    heures, maximum = analyse.depassements(cache)
    eleves, nb_concernes = analyse.eleves_concernes(etablissements)
    top5 = analyse.classement(etablissements)
    debut, fin = analyse.periode(cache)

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
        "par_etablissement": etablissements.to_dict("records"),
    }
    afficher_resultats(resultats, top5, appels, len(points))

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
    image = graphiques.creer_bilan(cache, moyennes_type, top5)

    print()
    print("Fichiers produits : rapport.csv, rapport.json"
          + (", " + image if image else " (bilan.png non cree : pas de donnees API)"))


if __name__ == "__main__":
    main()
