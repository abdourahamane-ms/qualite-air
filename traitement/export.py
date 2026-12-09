
"""Ecriture des sorties : rapport.csv et rapport.json."""
import csv
import json
import math


def ecrire_csv(lignes, chemin):
    """Ecrit une liste de dictionnaires dans un fichier CSV."""
    if len(lignes) == 0:
        return 0

    colonnes = list(lignes[0].keys())

    with open(chemin, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=colonnes)
        writer.writeheader()
        writer.writerows(lignes)

    return len(lignes)


def rendre_json_compatible(valeur):
    """Transforme une valeur pour que json.dump l'accepte."""
    if isinstance(valeur, dict):
        return {
            str(cle): rendre_json_compatible(v)
            for cle, v in valeur.items()
        }

    if isinstance(valeur, (list, tuple)):
        return [rendre_json_compatible(v) for v in valeur]

    if hasattr(valeur, "item"):
        valeur = valeur.item()

    if isinstance(valeur, float) and math.isnan(valeur):
        return None

    return valeur


def ecrire_json(donnees, chemin):
    """Ecrit le dictionnaire des resultats agreges dans un fichier JSON."""
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(
            rendre_json_compatible(donnees),
            f,
            indent=2,
            ensure_ascii=False
        )

    return chemin


if __name__ == "__main__":
    exemple = [
        {"etablissement": "Lycee A", "ville": "Paris", "pm2_5_moy": 12.5},
        {"etablissement": "Creche B", "ville": "Lyon", "pm2_5_moy": None}
    ]

    print(ecrire_csv(exemple, "test_export.csv"), "lignes ecrites")

    print(ecrire_json(
        {
            "source": "test",
            "valeur": float("nan"),
            "liste": [1, 2]
        },
        "test_export.json"
    ))
