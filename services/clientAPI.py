import json
import os
import requests

ENDPOINT = "https://climate-api.open-meteo.com/v1/climate"


def recuperer_et_sauvegarder_climat(
    lat,
    lon,
    modeles,
    debut,
    fin,
    variables,
    nom_fichier="resultat_climat.json",
    timezone="Europe/Paris",
):
  params = {
      "latitude": lat,
      "longitude": lon,
      "models": modeles,
      "start_date": debut,
      "end_date": fin,
      "daily": variables,
      "timezone": timezone,
  }

  api_key = os.environ.get("OPENMETEO_API_KEY")
  if api_key:
    params["apikey"] = api_key
    endpoint = "https://customer-climate-api.open-meteo.com/v1/climate"
  else:
    endpoint = ENDPOINT

  try:
    reponse = requests.get(endpoint, params=params, timeout=30)
    print("URL appelée :", reponse.url)

    reponse.raise_for_status()
    data = reponse.json()

    # Détermine le chemin absolu basé sur l'emplacement du script Python
    chemin_actuel = os.path.dirname(os.path.abspath(__file__))
    chemin_complet = os.path.join(chemin_actuel, nom_fichier)

    # Enregistrement effectif du fichier JSON
    with open(chemin_complet, "w", encoding="utf-8") as f:
      json.dump(data, f, ensure_ascii=False, indent=4)

    print(f"Succès ! Fichier enregistré exactement ici : {chemin_complet}")
    return data

  except requests.exceptions.RequestException as erreur:
    print(f"Erreur réseau ou HTTP lors de l'appel à l'API : {erreur}")
    return None
  except (ValueError, KeyError) as erreur:
    print(f"Erreur lors du parsing de la réponse JSON : {erreur}")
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

  recuperer_et_sauvegarder_climat(lat, lon, modeles, debut, fin, variables)