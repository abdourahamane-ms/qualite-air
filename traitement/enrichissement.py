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
    reponse = requests.get(URL_API, params=parametres, timeout=5)

    # On vérifie le statut AVANT d'appeler .json().
    if reponse.status_code != 200:
        return None

    donnees = reponse.json()
    return donnees["hourly"]


if __name__ == "__main__":
    # Test rapide du module : python -m traitement.enrichissement
    resultat = appeler_api(47.40, 0.67)
    if resultat is None:
        print("Pas de reponse de l'API")
    else:
        print(resultat["time"][:3], resultat["pm2_5"][:3])
