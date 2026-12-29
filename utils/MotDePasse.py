import base64
import hashlib
import hmac
import math
import os

import bcrypt


class MotDePasse:
    @staticmethod
    def _poivrer(mdp_clair: str) -> bytes:
        poivre = os.environ.get("POIVRE", "").strip()
        if not poivre:
            raise RuntimeError("La variable d'environnement POIVRE est obligatoire")
        return hmac.new(
            poivre.encode("utf-8"),
            mdp_clair.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest().encode("utf-8")

    @staticmethod
    def hacher(mdp_clair: str) -> str:
        mdp_poivre = MotDePasse._poivrer(mdp_clair)
        return bcrypt.hashpw(mdp_poivre, bcrypt.gensalt()).decode("utf-8")

    @staticmethod
    def verifier(mdp_clair: str, mdp_hache: str) -> bool:
        mdp_poivre = MotDePasse._poivrer(mdp_clair)
        return bcrypt.checkpw(mdp_poivre, mdp_hache.encode("utf-8"))

    @staticmethod
    def generer_chaine_aleatoire(nb_caracteres: int = 22) -> str:
        octets_aleatoires = os.urandom(math.ceil(nb_caracteres * 6 / 8))
        return base64.b64encode(octets_aleatoires).decode("utf-8")[:nb_caracteres]

# print(MotDePasse.generer_chaine_aleatoire())