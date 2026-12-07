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


if __name__ == "__main__":
    # Test rapide du module : python -m traitement.enrichissement
    resultat = appeler_api(47.40, 0.67)
    if resultat is None:
        print("Aucun résultat (réseau ou API indisponible)")
    else:
        print(len(resultat["time"]), "heures reçues")
        print("Premières valeurs PM2,5 :", resultat["pm2_5"][:5])
