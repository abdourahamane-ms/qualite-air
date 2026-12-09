"""Analyse : les calculs pandas et NumPy du projet.

Aucune fonction n'affiche : chacune renvoie son resultat. L'affichage se
fait dans main.py.
"""

import math
import numpy as np
import pandas as pd


# =====================================================================
# Moyennes et maximums par point, regroupements par type, classement
# =====================================================================
# Les fonctions recoivent :
# - les lignes valides (liste de dictionnaires venant de lecture.py) ;
# - le cache de l'API {(latitude, longitude): bloc horaire ou None}.

# Nos noms de colonnes -> noms des polluants dans la reponse de l'API.
POLLUANTS = {"pm10": "pm10", "pm2_5": "pm2_5", "no2": "nitrogen_dioxide"}


def serie(horaire, polluant_api):
    """Valeurs horaires d'un polluant sous forme de tableau NumPy.

    L'API met null (None en Python) quand une heure manque : avec
    dtype=float, None devient nan ("pas un nombre"), que les fonctions
    np.nanmean et np.nanmax savent ignorer.
    """
    return np.array(horaire[polluant_api], dtype=float)


def stats_point(horaire):
    """Moyenne et maximum de chaque polluant pour un point.

    Renvoie un dictionnaire, ou des valeurs vides si l'API n'a rien donne.
    """
    stats = {}
    for nom, nom_api in POLLUANTS.items():
        if horaire is None:
            stats[nom + "_moy"] = None
            stats[nom + "_max"] = None
        else:
            valeurs = serie(horaire, nom_api)
            stats[nom + "_moy"] = round(float(np.nanmean(valeurs)), 2)
            stats[nom + "_max"] = round(float(np.nanmax(valeurs)), 2)
    return stats


def lignes_enrichies(lignes, cache):
    """Ajoute a chaque ligne valide les statistiques de son point.

    C'est le contenu de rapport.csv : colonnes d'origine + colonnes API.
    """
    resultat = []
    for ligne in lignes:
        horaire = cache.get((ligne["latitude"], ligne["longitude"]))
        nouvelle = dict(ligne)              # copie : on ne modifie pas l'original
        nouvelle.update(stats_point(horaire))
        resultat.append(nouvelle)
    return resultat


def par_etablissement(lignes_api):
    """Un seul enregistrement par etablissement (nom + ville).

    Le fichier contient plusieurs releves par etablissement : sans ce
    dedoublonnage, on compterait les memes eleves plusieurs fois.
    """
    tableau = pd.DataFrame(lignes_api)
    tableau = tableau.drop_duplicates(subset=["etablissement", "ville"])
    return tableau.drop(columns=["date_releve"]).reset_index(drop=True)


def moyenne_par_type(etablissements):
    """Moyenne des trois polluants par type d'etablissement, triee
    de la plus polluee a la moins polluee."""
    colonnes = ["pm10_moy", "pm2_5_moy", "no2_moy"]
    moyennes = etablissements.groupby("type")[colonnes].mean()
    # Moyenne des trois polluants, pour pouvoir trier sur un seul nombre.
    moyennes["moyenne_3_polluants"] = moyennes[colonnes].mean(axis=1)
    moyennes = moyennes.sort_values("moyenne_3_polluants", ascending=False)
    return moyennes.round(2)


def resume_par_type(etablissements):
    """Plusieurs statistiques par type, avec agg."""
    resume = etablissements.groupby("type").agg(
        nb_etablissements=("etablissement", "count"),
        effectif_total=("effectif", "sum"),
        pm2_5_moyenne=("pm2_5_moy", "mean"),
        pm2_5_pic=("pm2_5_max", "max"),
    )
    return resume.round(2)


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


def ajouter_niveaux(etablissements):
    """Ajoute la colonne "niveau_air" au tableau des etablissements.

    pd.cut range toute la colonne d'un coup dans les tranches [0, 5[,
    [5, 15[ et [15, infini[ (right=False : la borne de droite est exclue,
    comme dans niveau()). C'est vectorise : pas de boucle, contrairement
    a apply. On travaille sur une copie pour ne pas modifier le tableau recu.
    """
    tableau = etablissements.copy()
    # Sans reponse de l'API, la colonne contient des None (type "object") et
    # pd.cut plante. pd.to_numeric les transforme en NaN, que pd.cut accepte.
    pm25 = pd.to_numeric(tableau["pm2_5_moy"])
    niveaux = pd.cut(pm25,
                     bins=[0] + BORNES + [float("inf")],
                     labels=NIVEAUX, right=False)
    # Sans donnees API, pd.cut met NaN. "Inconnu" n'est pas une des
    # etiquettes : il faut l'ajouter avant de remplir les NaN.
    tableau["niveau_air"] = niveaux.cat.add_categories(INCONNU).fillna(INCONNU)
    return tableau


# =====================================================================
# Resultats par ville et par moment de la journee
# =====================================================================
# resume_par_ville est un regroupement pandas ; les fonctions suivantes
# travaillent avec NumPy sur les mesures horaires du cache de l'API.


def resume_par_ville(etablissements):
    """Nombre d'etablissements, eleves et PM2,5 moyenne pour chaque ville,
    de la ville la plus polluee a la moins polluee."""
    tableau = etablissements.copy()
    # Eleves exposes : l'effectif si l'etablissement a eu au moins une heure
    # au-dessus du seuil, 0 sinon. np.where choisit ligne par ligne.
    heures = tableau["heures_pm25_sup_15"].fillna(0)
    tableau["eleves_exposes"] = np.where(heures > 0, tableau["effectif"], 0)
    resume = tableau.groupby("ville").agg(
        nb_etablissements=("etablissement", "count"),
        effectif_total=("effectif", "sum"),
        eleves_exposes=("eleves_exposes", "sum"),
        pm2_5_moyenne=("pm2_5_moy", "mean"),
    )
    # Part des eleves exposes, en pourcentage.
    resume["part_exposes_pct"] = (resume["eleves_exposes"]
                                  / resume["effectif_total"] * 100)
    resume = resume.sort_values("pm2_5_moyenne", ascending=False)
    return resume.round(2)


if __name__ == "__main__":
    # Test du module seul : python -m traitement.analyse
    # Chaque partie a ses propres fausses donnees : pas besoin du reseau
    # ni du CSV.
    print("--- Moyennes, regroupements et classement")
    faux_cache = {
        (48.0, 2.0): {"time": ["t1", "t2", "t3"], "pm10": [20, 30, None],
                      "pm2_5": [10, 18, 16], "nitrogen_dioxide": [5, 6, 7]},
        (45.0, 5.0): None,
    }
    fausses_lignes = [
        {"etablissement": "Lycee A", "type": "Lycee", "ville": "Paris",
         "latitude": 48.0, "longitude": 2.0, "effectif": 500,
         "date_releve": "2026-01-01"},
        {"etablissement": "Lycee A", "type": "Lycee", "ville": "Paris",
         "latitude": 48.0, "longitude": 2.0, "effectif": 500,
         "date_releve": "2026-02-01"},
        {"etablissement": "Creche B", "type": "Creche", "ville": "Lyon",
         "latitude": 45.0, "longitude": 5.0, "effectif": 80,
         "date_releve": "2026-01-01"},
    ]
    enrichies = lignes_enrichies(fausses_lignes, faux_cache)
    etabs = par_etablissement(enrichies)
    print(etabs)
    print(moyenne_par_type(etabs))
    print(resume_par_type(etabs))

    print("--- Niveau de l'air")
    for valeur in [3.2, 5, 12.8, 15, 26.5, None]:
        print(valeur, "->", niveau(valeur))
    faux_niveaux = pd.DataFrame([
        {"etablissement": "Lycee A", "ville": "Paris", "type": "Lycee",
         "effectif": 500, "pm2_5_moy": 18.4},
        {"etablissement": "Creche B", "ville": "Lyon", "type": "Creche",
         "effectif": 80, "pm2_5_moy": 4.1},
        {"etablissement": "College C", "ville": "Lille", "type": "College",
         "effectif": 650, "pm2_5_moy": 16.0},
        {"etablissement": "Ecole D", "ville": "Brest", "type": "Ecole primaire",
         "effectif": 200, "pm2_5_moy": float("nan")},
    ])
    avec_niveaux = ajouter_niveaux(faux_niveaux)
    print(avec_niveaux[["etablissement", "pm2_5_moy", "niveau_air"]])

    print("--- Villes")
    faux_villes = pd.DataFrame([
        {"etablissement": "Lycee A", "ville": "Paris", "effectif": 500,
         "pm2_5_moy": 18.0, "heures_pm25_sup_15": 40},
        {"etablissement": "College B", "ville": "Paris", "effectif": 300,
         "pm2_5_moy": 10.0, "heures_pm25_sup_15": 0},
        {"etablissement": "Creche C", "ville": "Lyon", "effectif": 80,
         "pm2_5_moy": 9.0, "heures_pm25_sup_15": 0},
    ])
    # to_string() affiche toutes les colonnes, meme si le tableau est large
    print(resume_par_ville(faux_villes).to_string())


def stats_point(horaire):
    """Moyenne et maximum de chaque polluant pour un point.

    Renvoie un dictionnaire, ou des valeurs vides si l'API n'a rien donne.
    """
    stats = {}
    for nom, nom_api in POLLUANTS.items():
        if horaire is None:
            stats[nom + "_moy"] = None
            stats[nom + "_max"] = None
        else:
            valeurs = serie(horaire, nom_api)
            stats[nom + "_moy"] = round(float(np.nanmean(valeurs)), 2)
            stats[nom + "_max"] = round(float(np.nanmax(valeurs)), 2)
    return stats


def lignes_enrichies(lignes, cache):
    """Ajoute a chaque ligne valide les statistiques de son point.

    C'est le contenu de rapport.csv : colonnes d'origine + colonnes API.
    """
    resultat = []
    for ligne in lignes:
        horaire = cache.get((ligne["latitude"], ligne["longitude"]))
        nouvelle = dict(ligne)              # copie : on ne modifie pas l'original
        nouvelle.update(stats_point(horaire))
        resultat.append(nouvelle)
    return resultat


def par_etablissement(lignes_api):
    """Un seul enregistrement par etablissement (nom + ville).

    Le fichier contient plusieurs releves par etablissement : sans ce
    dedoublonnage, on compterait les memes eleves plusieurs fois.
    """
    tableau = pd.DataFrame(lignes_api)
    tableau = tableau.drop_duplicates(subset=["etablissement", "ville"])
    return tableau.drop(columns=["date_releve"]).reset_index(drop=True)


def moyenne_par_type(etablissements):
    """Moyenne des trois polluants par type d'etablissement, triee
    de la plus polluee a la moins polluee."""
    colonnes = ["pm10_moy", "pm2_5_moy", "no2_moy"]
    moyennes = etablissements.groupby("type")[colonnes].mean()
    # Moyenne des trois polluants, pour pouvoir trier sur un seul nombre.
    moyennes["moyenne_3_polluants"] = moyennes[colonnes].mean(axis=1)
    moyennes = moyennes.sort_values("moyenne_3_polluants", ascending=False)
    return moyennes.round(2)


def resume_par_type(etablissements):
    """Plusieurs statistiques par type, avec agg."""
    resume = etablissements.groupby("type").agg(
        nb_etablissements=("etablissement", "count"),
        effectif_total=("effectif", "sum"),
        pm2_5_moyenne=("pm2_5_moy", "mean"),
        pm2_5_pic=("pm2_5_max", "max"),
    )
    return resume.round(2)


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


def ajouter_niveaux(etablissements):
    """Ajoute la colonne "niveau_air" au tableau des etablissements.

    pd.cut range toute la colonne d'un coup dans les tranches [0, 5[,
    [5, 15[ et [15, infini[ (right=False : la borne de droite est exclue,
    comme dans niveau()). C'est vectorise : pas de boucle, contrairement
    a apply. On travaille sur une copie pour ne pas modifier le tableau recu.
    """
    tableau = etablissements.copy()
    # Sans reponse de l'API, la colonne contient des None (type "object") et
    # pd.cut plante. pd.to_numeric les transforme en NaN, que pd.cut accepte.
    pm25 = pd.to_numeric(tableau["pm2_5_moy"])
    niveaux = pd.cut(pm25,
                     bins=[0] + BORNES + [float("inf")],
                     labels=NIVEAUX, right=False)
    # Sans donnees API, pd.cut met NaN. "Inconnu" n'est pas une des
    # etiquettes : il faut l'ajouter avant de remplir les NaN.
    tableau["niveau_air"] = niveaux.cat.add_categories(INCONNU).fillna(INCONNU)
    return tableau


def repartition_niveaux(etablissements):
    """Nombre d'etablissements et d'eleves pour chaque niveau.

    Le tableau doit deja avoir la colonne "niveau_air".
    reindex remet les niveaux dans l'ordre logique (Bon, Moyen, Mauvais,
    Inconnu) et met 0 pour un niveau absent.
    """
    # observed=False : garde aussi les niveaux sans aucun etablissement.
    resume = etablissements.groupby("niveau_air", observed=False).agg(
        nb_etablissements=("etablissement", "count"),
        eleves=("effectif", "sum"),
    )
    ordre = NIVEAUX + [INCONNU]
    resume = resume.reindex(ordre, fill_value=0)
    return resume.astype(int)


# =====================================================================
# Resultats par ville et par moment de la journee
# =====================================================================
# resume_par_ville est un regroupement pandas ; les fonctions suivantes
# travaillent avec NumPy sur les mesures horaires du cache de l'API.


def resume_par_ville(etablissements):
    """Nombre d'etablissements, eleves et PM2,5 moyenne pour chaque ville,
    de la ville la plus polluee a la moins polluee."""
    tableau = etablissements.copy()
    # Eleves exposes : l'effectif si l'etablissement a eu au moins une heure
    # au-dessus du seuil, 0 sinon. np.where choisit ligne par ligne.
    heures = tableau["heures_pm25_sup_15"].fillna(0)
    tableau["eleves_exposes"] = np.where(heures > 0, tableau["effectif"], 0)
    resume = tableau.groupby("ville").agg(
        nb_etablissements=("etablissement", "count"),
        effectif_total=("effectif", "sum"),
        eleves_exposes=("eleves_exposes", "sum"),
        pm2_5_moyenne=("pm2_5_moy", "mean"),
    )
    # Part des eleves exposes, en pourcentage.
    resume["part_exposes_pct"] = (resume["eleves_exposes"]
                                  / resume["effectif_total"] * 100)
    resume = resume.sort_values("pm2_5_moyenne", ascending=False)
    return resume.round(2)


if __name__ == "__main__":
    # Test du module seul : python -m traitement.analyse
    # Chaque partie a ses propres fausses donnees : pas besoin du reseau
    # ni du CSV.
    print("--- Moyennes, regroupements et classement")
    faux_cache = {
        (48.0, 2.0): {"time": ["t1", "t2", "t3"], "pm10": [20, 30, None],
                      "pm2_5": [10, 18, 16], "nitrogen_dioxide": [5, 6, 7]},
        (45.0, 5.0): None,
    }
    fausses_lignes = [
        {"etablissement": "Lycee A", "type": "Lycee", "ville": "Paris",
         "latitude": 48.0, "longitude": 2.0, "effectif": 500,
         "date_releve": "2026-01-01"},
        {"etablissement": "Lycee A", "type": "Lycee", "ville": "Paris",
         "latitude": 48.0, "longitude": 2.0, "effectif": 500,
         "date_releve": "2026-02-01"},
        {"etablissement": "Creche B", "type": "Creche", "ville": "Lyon",
         "latitude": 45.0, "longitude": 5.0, "effectif": 80,
         "date_releve": "2026-01-01"},
    ]
    enrichies = lignes_enrichies(fausses_lignes, faux_cache)
    etabs = par_etablissement(enrichies)
    print(etabs)
    print(moyenne_par_type(etabs))
    print(resume_par_type(etabs))

    print("--- Niveau de l'air")
    for valeur in [3.2, 5, 12.8, 15, 26.5, None]:
        print(valeur, "->", niveau(valeur))
    faux_niveaux = pd.DataFrame([
        {"etablissement": "Lycee A", "ville": "Paris", "type": "Lycee",
         "effectif": 500, "pm2_5_moy": 18.4},
        {"etablissement": "Creche B", "ville": "Lyon", "type": "Creche",
         "effectif": 80, "pm2_5_moy": 4.1},
        {"etablissement": "College C", "ville": "Lille", "type": "College",
         "effectif": 650, "pm2_5_moy": 16.0},
        {"etablissement": "Ecole D", "ville": "Brest", "type": "Ecole primaire",
         "effectif": 200, "pm2_5_moy": float("nan")},
    ])
    avec_niveaux = ajouter_niveaux(faux_niveaux)
    print(avec_niveaux[["etablissement", "pm2_5_moy", "niveau_air"]])
    print(repartition_niveaux(avec_niveaux))

    print("--- Villes")
    faux_villes = pd.DataFrame([
        {"etablissement": "Lycee A", "ville": "Paris", "effectif": 500,
         "pm2_5_moy": 18.0, "heures_pm25_sup_15": 40},
        {"etablissement": "College B", "ville": "Paris", "effectif": 300,
         "pm2_5_moy": 10.0, "heures_pm25_sup_15": 0},
        {"etablissement": "Creche C", "ville": "Lyon", "effectif": 80,
         "pm2_5_moy": 9.0, "heures_pm25_sup_15": 0},
    ])
    # to_string() affiche toutes les colonnes, meme si le tableau est large
    print(resume_par_ville(faux_villes).to_string())
