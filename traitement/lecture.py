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

# France metropolitaine, d'apres le sujet.
LAT_MIN, LAT_MAX = 41, 52
LON_MIN, LON_MAX = -5, 10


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


def normaliser(ligne):
    """Renvoie une copie de la ligne : espaces retires, casse homogene.

    "  ECOLE PRIMAIRE  " devient "Ecole primaire", " orleans " devient
    "Orleans".
    """
    propre = {}
    for colonne in COLONNES:
        propre[colonne] = ligne[colonne].strip()
    propre["type"] = propre["type"].capitalize()
    propre["ville"] = propre["ville"].title()
    return propre


def en_france(latitude, longitude):
    """Vrai si le point est en France metropolitaine."""
    return LAT_MIN <= latitude <= LAT_MAX and LON_MIN <= longitude <= LON_MAX


if __name__ == "__main__":
    # Test du module seul : python -m traitement.lecture
    brutes = charger_csv("donnees.csv")
    print(explorer(brutes))
    print(normaliser({"etablissement": " Lycee Petit ", "type": "  LYCEE ",
                      "ville": " reims ", "latitude": "49.2",
                      "longitude": "4.0", "effectif": "1173",
                      "date_releve": "2026-04-15"}))
    print(en_france(48.85, 2.35), en_france(999.99, 2.35))
