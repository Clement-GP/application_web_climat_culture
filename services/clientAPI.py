import json
import os
import requests

from cache import (
    charger_cache,
    sauvegarder_cache,
    creer_cle,
)

ENDPOINT = "https://climate-api.open-meteo.com/v1/climate"


def recuperer_et_sauvegarder_climat(
    lat,
    lon,
    modeles,
    debut,
    fin,
    variables,
    nom_fichier="resultat_climat.json",
):
    params = {
        "latitude": lat,
        "longitude": lon,
        "models": modeles,
        "start_date": debut,
        "end_date": fin,
        "daily": variables,
    }

    # Vérification du cache
    cache = charger_cache()
    cle = creer_cle(lat, lon, modeles, debut, fin, variables)

    if cle in cache:
        print("Données récupérées depuis le cache.")
        return cache[cle]

    # Si les données ne sont pas en cache, appel à l'API
    api_key = os.environ.get("OPENMETEO_API_KEY")

    if api_key:
        params["apikey"] = api_key
        endpoint = (
            "https://customer-climate-api.open-meteo.com/v1/climate"
        )
    else:
        endpoint = ENDPOINT

    try:
        reponse = requests.get(
            endpoint,
            params=params,
            timeout=30,
        )
        print("URL appelée :", reponse.url)

        reponse.raise_for_status()
        data = reponse.json()

        champs_a_supprimer = [
                  "generationtime_ms",
                  "utc_offset_seconds",
                  "timezone",
                  "timezone_abbreviation",
                  "elevation",
                ]
        
        for champ in champs_a_supprimer:
            data.pop(champ, None)

        champs_a_supprimer = [
          "generationtime_ms",
          "utc_offset_seconds",
          "timezone",
          "timezone_abbreviation",
          "elevation",
        ]

        for champ in champs_a_supprimer:
            data.pop(champ, None)

        # Enregistrement du résultat dans le fichier original
        chemin_actuel = os.path.dirname(os.path.abspath(__file__))
        chemin_complet = os.path.join(chemin_actuel, nom_fichier)

        with open(chemin_complet, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

        print("Fichier enregistré :", chemin_complet)

        # Ajout des données au cache
        cache[cle] = data
        sauvegarder_cache(cache)

        print("Données ajoutées au cache.")
        return data

    except requests.exceptions.RequestException as erreur:
        print("Erreur réseau ou HTTP :", erreur)
        return None

    except (ValueError, KeyError) as erreur:
        print("Erreur lors du traitement JSON :", erreur)
        return None


if __name__ == "__main__":
    lat = 48.8799
    lon = 2.4206
    debut = "2000-01-01"
    fin = "2001-01-01"
    modeles = "MRI_AGCM3_2_S,EC_Earth3P_HR"

    variables = (
        "temperature_2m_mean,temperature_2m_min,temperature_2m_max,"
        "precipitation_sum"
    )

    recuperer_et_sauvegarder_climat(
        lat, lon, modeles, debut, fin, variables
    )
