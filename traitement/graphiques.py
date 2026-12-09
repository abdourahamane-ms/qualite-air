"""Bilan visuel : quatre graphiques reunis dans une seule image, bilan.png.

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


if __name__ == "__main__":
    # Test avec de fausses donnees : deux points, quatre heures.
    faux_cache = {(48.0, 2.0): {"pm2_5": [10, 20, 30, None]},
                  (45.0, 5.0): {"pm2_5": [12, 14, 16, 18]},
                  (44.0, 1.0): None}
    print(courbe_moyenne_pm25(faux_cache))       # [11. 17. 23. 18.]
