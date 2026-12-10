"""Ecriture des sorties : rapport.csv, rapport.json et l'image bilan.png."""

import csv
import json
import math

import matplotlib
matplotlib.use("Agg")        # dessine dans un fichier, sans ouvrir de fenetre
import matplotlib.pyplot as plt
import numpy as np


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


def rendre_json_compatible(valeur):
    """Transforme une valeur pour que json.dump l'accepte.

    - nan (mesure manquante) n'existe pas en JSON : on ecrit null ;
    - les nombres NumPy (int64, float64) deviennent des nombres Python ;
    - on traite aussi le contenu des dictionnaires et des listes.
    """
    if isinstance(valeur, dict):
        return {str(cle): rendre_json_compatible(v) for cle, v in valeur.items()}
    if isinstance(valeur, (list, tuple)):
        return [rendre_json_compatible(v) for v in valeur]
    if hasattr(valeur, "item"):            # nombre NumPy -> nombre Python
        valeur = valeur.item()
    if isinstance(valeur, float) and math.isnan(valeur):
        return None
    return valeur


def ecrire_json(donnees, chemin):
    """Ecrit le dictionnaire des resultats agreges dans un fichier JSON."""
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(rendre_json_compatible(donnees), f, indent=2,
                  ensure_ascii=False)
    return chemin


# Bilan visuel : quatre graphiques reunis dans une seule image, bilan.png.
# Chaque graphique repond a une question du sujet.


def courbe_moyenne_pm25(cache):
    """PM2,5 moyenne de tous les points, heure par heure.

    On empile les series (une ligne par point, une colonne par heure) puis
    on fait la moyenne avec axis=0 : la dimension des points disparait.
    """
    series = [np.array(h["pm2_5"], dtype=float)
              for h in cache.values() if h is not None]
    if len(series) == 0:
        return None
    tableau = np.array(series)               # shape (nb_points, nb_heures)
    # Heures vides pour tous les points (fin de prevision) : on les laisse a
    # nan, la courbe s'arrete simplement plus tot.
    moyenne = np.full(tableau.shape[1], np.nan)
    avec_valeur = ~np.isnan(tableau).all(axis=0)
    moyenne[avec_valeur] = np.nanmean(tableau[:, avec_valeur], axis=0)
    return moyenne

# Seuil de PM2,5 donne par le sujet (trait rouge sur les graphiques).
SEUIL_PM25 = 15


def creer_bilan(cache, moyennes_type, top5, chemin="bilan.png"):
    """Cree bilan.png et renvoie son chemin, ou None sans donnees API."""
    moyenne_horaire = courbe_moyenne_pm25(cache)
    if moyenne_horaire is None:
        return None
    toutes = np.concatenate([np.array(h["pm2_5"], dtype=float)
                             for h in cache.values() if h is not None])

    plt.figure(figsize=(14, 9))

    # 1. Comment la pollution evolue-t-elle ? -> une ligne
    plt.subplot(2, 2, 1)
    plt.plot(range(len(moyenne_horaire)), moyenne_horaire, color="blue")
    plt.axhline(SEUIL_PM25, color="red", linestyle="--", label="Seuil 15")
    plt.title("PM2,5 moyenne, heure par heure")
    plt.xlabel("Heures depuis le debut de la periode")
    plt.ylabel("PM2,5 (µg/m³)")
    plt.legend()
    plt.grid(True, linestyle="--", alpha=0.5)

    # 2. Comment les valeurs se repartissent-elles ? -> un histogramme
    plt.subplot(2, 2, 2)
    plt.hist(toutes[~np.isnan(toutes)], bins=20, color="blue", alpha=0.7,
             edgecolor="black")
    plt.axvline(SEUIL_PM25, color="red", linestyle="--", label="Seuil 15")
    plt.title("Repartition des mesures horaires de PM2,5")
    plt.xlabel("PM2,5 (µg/m³)")
    plt.ylabel("Nombre d'heures")
    plt.legend()
    plt.grid(axis="y", linestyle="--", alpha=0.5)

    # 3. Quel type d'etablissement est le plus expose ? -> barres triees
    plt.subplot(2, 2, 3)
    tri = moyennes_type.sort_values("moyenne_3_polluants")
    plt.barh(tri.index, tri["moyenne_3_polluants"], color="green", alpha=0.8)
    plt.title("Moyenne des 3 polluants par type")
    plt.xlabel("µg/m³ (l'axe part de zero)")
    plt.grid(axis="x", linestyle="--", alpha=0.5)

    # 4. Quels etablissements sont en tete ? -> barres triees
    plt.subplot(2, 2, 4)
    tri = top5.sort_values("pm2_5_moy")
    noms = [e + " (" + v + ")" for e, v in zip(tri["etablissement"], tri["ville"])]
    plt.barh(noms, tri["pm2_5_moy"], color="orange", alpha=0.8)
    plt.title("Top 5 : PM2,5 moyenne la plus haute")
    plt.xlabel("PM2,5 (µg/m³)")
    plt.grid(axis="x", linestyle="--", alpha=0.5)

    plt.tight_layout()                  # evite que les titres se chevauchent
    plt.savefig(chemin, dpi=150)        # savefig AVANT de fermer la figure
    plt.close()
    return chemin


if __name__ == "__main__":
    # Test du module seul : python -m traitement.export
    exemple = [{"etablissement": "Lycee A", "ville": "Paris", "pm2_5_moy": 12.5},
               {"etablissement": "Creche B", "ville": "Lyon", "pm2_5_moy": None}]
    print(ecrire_csv(exemple, "test_export.csv"), "lignes ecrites")
    print(ecrire_json({"source": "test", "valeur": float("nan"),
                       "liste": [1, 2]}, "test_export.json"))
    # Test du graphique : deux points, quatre heures.
    faux_cache = {(48.0, 2.0): {"pm2_5": [10, 20, 30, None]},
                  (45.0, 5.0): {"pm2_5": [12, 14, 16, 18]},
                  (44.0, 1.0): None}
    print(courbe_moyenne_pm25(faux_cache))       # [11. 17. 23. 18.]
