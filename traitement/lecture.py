"""Lecture, exploration et nettoyage du fichier des etablissements.

Aucune fonction n'affiche : chacune renvoie son resultat.
L'affichage se fait dans main.py.
"""

import csv

# Colonnes du fichier fourni. Elles sont toutes obligatoires.
COLONNES = ["etablissement", "type", "ville", "latitude", "longitude",
            "effectif", "date_releve"]

# Colonnes qui devraient contenir des nombres.
COLONNES_NUMERIQUES = ["latitude", "longitude", "effectif"]


def charger_csv(chemin):
    """Lit le CSV et renvoie une liste de dictionnaires (une par ligne)."""
    with open(chemin, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def est_nombre(texte):
    """Vrai si le texte peut se convertir en nombre ("12.5" oui, "abc" non)."""
    try:
        float(texte)
        return True
    except ValueError:
        return False


def explorer(lignes):
    """Decrit le fichier brut : forme, colonnes, types, valeurs manquantes."""
    colonnes = list(lignes[0].keys())

    manquantes = {}
    types = {}
    for colonne in colonnes:
        valeurs = [ligne[colonne].strip() for ligne in lignes]
        remplies = [v for v in valeurs if v != ""]
        manquantes[colonne] = len(valeurs) - len(remplies)
        # Dans un CSV tout est du texte : on regarde si TOUTES les valeurs
        # remplies pourraient etre des nombres.
        if all(est_nombre(v) for v in remplies):
            types[colonne] = "nombre"
        else:
            types[colonne] = "texte"

    # Colonnes attendues en nombre, mais qui contiennent du texte.
    a_convertir = [c for c in COLONNES_NUMERIQUES if types[c] == "texte"]

    return {
        "forme": (len(lignes), len(colonnes)),
        "colonnes": colonnes,
        "types": types,
        "manquantes": manquantes,
        "colonnes_a_convertir": a_convertir,
    }


if __name__ == "__main__":
    # Test du module seul : python -m traitement.lecture
    brutes = charger_csv("5_etablissements.csv")
    print(explorer(brutes))
