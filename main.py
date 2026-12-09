"""Point d'entree du programme : python main.py

Ce fichier ne fait qu'enchainer les etapes et afficher le bilan.
Tout le travail est fait dans le paquet traitement/.
"""

from traitement import lecture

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


def main():
    # Etape 1 : lire et explorer
    brutes = lecture.charger_csv(FICHIER)
    afficher_exploration(lecture.explorer(brutes))

    # Etape 2 : nettoyer
    valides, rejets = lecture.nettoyer(brutes)
    afficher_nettoyage(len(brutes), len(valides), rejets)


if __name__ == "__main__":
    main()
