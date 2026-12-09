"""Enrichissement avec l'API publique Open-Meteo (qualité de l'air).

L'API est gratuite, sans clé et sans inscription.
"""

import requests

URL_API = "https://air-quality-api.open-meteo.com/v1/air-quality"

# Polluants demandés à l'API (noms exacts de l'API).
POLLUANTS = ["pm10", "pm2_5", "nitrogen_dioxide"]


def appeler_api(latitude, longitude):
    """Interroge l'API pour un point.

    Renvoie le bloc "hourly" de la réponse (un dictionnaire avec "time"
    et une liste de valeurs par polluant), ou None en cas de problème.
    """
    parametres = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": ",".join(POLLUANTS),
        "timezone": "Europe/Paris",
    }
    try:
        # timeout=5 : sans lui, un réseau lent bloquerait le programme
        # sans rien afficher.
        reponse = requests.get(URL_API, params=parametres, timeout=5)
    except requests.RequestException:
        # Pas de réseau, délai dépassé, adresse introuvable...
        return None

    # On vérifie le statut AVANT d'appeler .json().
    if reponse.status_code != 200:
        return None

    donnees = reponse.json()

    # L'API peut répondre 200 sans aucun résultat exploitable.
    horaire = donnees.get("hourly")
    if not horaire or not horaire.get("time"):
        return None
    return horaire


def points_distincts(points):
    """Supprime les coordonnées répétées."""
    return list(dict.fromkeys(points))


def interroger_points(points):
    """Interroge l'API une seule fois par point distinct."""
    resultats = {}

    for latitude, longitude in points_distincts(points):
        resultats[(latitude, longitude)] = appeler_api(latitude, longitude)

    return resultats

    
if __name__ == "__main__":
    points = [
        (47.40, 0.67),
        (48.85, 2.35),
        (47.40, 0.67)
    ]

    resultats = interroger_points(points)

    print(len(points), "points dont 2 identiques ->",
          len(resultats), "appels")
