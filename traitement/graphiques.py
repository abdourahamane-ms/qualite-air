"""Bilan visuel : trois graphiques reunis dans une seule image, bilan.png.

Chaque graphique repond a une question du sujet.
"""

import matplotlib
matplotlib.use("Agg")        # dessine dans un fichier, sans ouvrir de fenetre
import matplotlib.pyplot as plt
import numpy as np

SEUIL_PM25 = 15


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
    return np.nanmean(tableau, axis=0)


def creer_bilan(cache, moyennes_type, top5, chemin="bilan.png"):
    """Cree une image reunissant trois graphiques du projet."""
    courbe = courbe_moyenne_pm25(cache)

    if courbe is None:
        return None

    fig, axes = plt.subplots(1, 3, figsize=(17, 5))

    # 1. Evolution horaire de la PM2,5
    axes[0].plot(range(len(courbe)), courbe, marker="o")
    axes[0].axhline(SEUIL_PM25, linestyle="--",
                    label=f"Seuil : {SEUIL_PM25}")
    axes[0].set_title("PM2,5 moyenne par heure")
    axes[0].set_xlabel("Heure")
    axes[0].set_ylabel("Concentration (µg/m³)")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    # 2. Moyenne des trois polluants par type
    if not moyennes_type.empty and "moyenne_3_polluants" in moyennes_type.columns:
        donnees = moyennes_type["moyenne_3_polluants"].dropna().sort_values()
        axes[1].barh(donnees.index.astype(str), donnees.values)
        axes[1].set_title("Moyenne des polluants par type")
        axes[1].set_xlabel("Concentration (µg/m³)")
    else:
        axes[1].text(0.5, 0.5, "Aucune donnee disponible",
                     ha="center", va="center")
        axes[1].set_title("Moyenne par type")

    # 3. Classement des etablissements
    if not top5.empty and "pm2_5_moy" in top5.columns:
        donnees = top5.dropna(subset=["pm2_5_moy"]).sort_values("pm2_5_moy")
        axes[2].barh(donnees["etablissement"], donnees["pm2_5_moy"])
        axes[2].set_title("Top 5 - PM2,5 moyenne")
        axes[2].set_xlabel("Concentration (µg/m³)")
    else:
        axes[2].text(0.5, 0.5, "Aucune donnee disponible",
                     ha="center", va="center")
        axes[2].set_title("Classement")

    fig.tight_layout()
    fig.savefig(chemin, dpi=150, bbox_inches="tight")
    plt.close(fig)

    return chemin


if __name__ == "__main__":
    # Test avec de fausses donnees : deux points, quatre heures.
    faux_cache = {(48.0, 2.0): {"pm2_5": [10, 20, 30, None]},
                  (45.0, 5.0): {"pm2_5": [12, 14, 16, 18]},
                  (44.0, 1.0): None}
    print(courbe_moyenne_pm25(faux_cache))       # [11. 17. 23. 18.]
