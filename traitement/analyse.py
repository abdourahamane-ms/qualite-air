"""Analyse : les calculs pandas et NumPy du projet.

Aucune fonction n'affiche : chacune renvoie son resultat. L'affichage se
fait dans main.py.
"""

import math


# =====================================================================
# Niveau de qualite de l'air de chaque etablissement
# =====================================================================
# On range la PM2,5 moyenne dans trois niveaux, avec deux reperes de
# l'Organisation mondiale de la sante (OMS, 2021) :
# - 5 µg/m3 : valeur recommandee en moyenne sur une annee ;
# - 15 µg/m3 : valeur recommandee sur une journee, c'est aussi le seuil
#   donne par le sujet.

# Bornes des niveaux, en µg/m3 : en dessous de 5 -> Bon, de 5 a 15 -> Moyen,
# 15 et plus -> Mauvais.
BORNES = [5, 15]
NIVEAUX = ["Bon", "Moyen", "Mauvais"]
INCONNU = "Inconnu"


def niveau(pm25):
    """Renvoie le niveau ("Bon", "Moyen", "Mauvais") d'une PM2,5 moyenne.

    Si l'API n'a rien donne, la valeur est None (ou nan dans un tableau
    pandas) : on renvoie "Inconnu" au lieu de planter.
    """
    if pm25 is None or math.isnan(pm25):
        return INCONNU
    # zip associe chaque borne a son niveau : (5, "Bon"), (15, "Moyen")
    for borne, nom in zip(BORNES, NIVEAUX):
        if pm25 < borne:
            return nom
    return NIVEAUX[-1]          # au-dessus de la derniere borne : Mauvais


if __name__ == "__main__":
    # Test du module seul : python -m traitement.analyse
    # Chaque partie a ses propres fausses donnees : pas besoin du reseau
    # ni du CSV.

    print("--- Niveau de l'air")
    for valeur in [3.2, 5, 12.8, 15, 26.5, None]:
        print(valeur, "->", niveau(valeur))
