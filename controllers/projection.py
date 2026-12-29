import logging

from flask import render_template, Blueprint, request, redirect, jsonify, url_for
from flask_login import current_user
from utils.sessionFlask import SessionFlask
from models.indicateurs_utils import *


projection_bp = Blueprint('projection', __name__)
logger = logging.getLogger(__name__)


def erreur_generique(message):
    logger.exception(message)
    return render_template("error.html"), 500

def proprietaire_courant():
    """Identifie l'utilisateur connecté ou le visiteur anonyme."""
    if current_user.is_authenticated:
        return {"identifiant": current_user.id}
    return {"id_session": SessionFlask.getSessionID()}


@projection_bp.route("/projection", methods=["GET"])
def projection():
    """Affiche le formulaire de sélection de commune et de culture pour la projection."""
    try:
        return render_template("projection/projection.html", **lister_choix_projection())
    except Exception:
        return erreur_generique("Échec lors de l'affichage de la projection")


@projection_bp.route("/projection/resultat", methods=["GET"])
def resultat():
    try:
        donnees = calculer_projection(
            request.args.get("commune"),
            request.args.get("culture"),
            request.args.get("horizon"),
            proprietaire_courant(),
        )
    except ErreurEnregistrement:
        logger.exception("Erreur d'enregistrement lors du calcul de projection")
        return render_template("error.html"), 400
    except Exception:
        return erreur_generique("Échec lors du calcul de projection")

    return render_template("projection/resultat.html", **donnees)


@projection_bp.route("/projection/historique")
def historique():
    try:
        donnees = recuperer_historique(proprietaire_courant())
        return render_template("projection/historique.html", **donnees)
    except Exception:
        return erreur_generique("Échec lors de la récupération de l'historique")


@projection_bp.route("/projection/actualiser", methods=["POST"])
def actualiser():
    """Supprime les indicateurs enregistrés pour la projection puis relance le calcul."""
    try:
        commune = request.form.get("commune")
        culture = request.form.get("culture")
        horizon = request.form.get("horizon")
        actualiser_indicateurs(commune, culture, horizon)
        return redirect(url_for("projection.resultat", commune=commune, culture=culture, horizon=horizon))
    except Exception:
        return erreur_generique("Échec lors de l'actualisation des indicateurs")


@projection_bp.route("/projection/clear", methods=["POST"])
def clear():
    try:
        supprimer_indicateurs(proprietaire_courant())
        return redirect("/projection/historique")
    except Exception:
        return erreur_generique("Échec lors de la suppression des indicateurs")


@projection_bp.route("/projection/session/clear", methods=["POST"])
def clear_anonymous_session():
    """Nettoie immédiatement les recherches d'un visiteur qui quitte le site."""
    try:
        if not current_user.is_authenticated:
            supprimer_indicateurs(proprietaire_courant(), anonymes_seulement=True)
        return jsonify({"ok": True})
    except Exception:
        logger.exception("Échec lors du nettoyage de la session anonyme")
        return jsonify({"ok": False, "erreur": "Une erreur est survenue"}), 500
