"""Ecriture des sorties : rapport.csv et rapport.json."""

import csv


def ecrire_csv(lignes, chemin):
    """Ecrit une ligne par enregistrement valide.

    Les colonnes sont celles du premier enregistrement : colonnes d'origine
    puis colonnes ajoutees par l'API et nos calculs.
    Renvoie le nombre de lignes ecrites.
    """
    if len(lignes) == 0:
        return 0
    colonnes = list(lignes[0].keys())
    # newline="" : sans lui, Windows ajoute une ligne vide entre chaque ligne.
    with open(chemin, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=colonnes)
        writer.writeheader()
        writer.writerows(lignes)
    return len(lignes)


if __name__ == "__main__":
    # Test du module seul : python -m traitement.export
    exemple = [{"etablissement": "Lycee A", "ville": "Paris", "pm2_5_moy": 12.5},
               {"etablissement": "Creche B", "ville": "Lyon", "pm2_5_moy": None}]
    print(ecrire_csv(exemple, "test_export.csv"), "lignes ecrites")
