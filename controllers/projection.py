from flask import render_template, Blueprint, request, redirect, jsonify, url_for
from flask_login import current_user
from utils.sessionFlask import SessionFlask
from models.indicateurs_utils import *


projection_bp = Blueprint('projection', __name__)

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
    except Exception as e:
        return render_template("error.html", erreur=str(e))


@projection_bp.route("/projection/resultat", methods=["GET"])
def resultat():
    try:
        donnees = calculer_projection(
            request.args.get("commune"),
            request.args.get("culture"),
            request.args.get("horizon"),
            proprietaire_courant(),
        )
    except ErreurEnregistrement as e:
        return render_template("error.html", erreur=str(e))
    except Exception as e:
        return render_template("error.html", erreur=str(e))

    return render_template("projection/resultat.html", **donnees)


@projection_bp.route("/projection/historique")
def historique():
    try:
        donnees = recuperer_historique(proprietaire_courant())
        return render_template("projection/historique.html", **donnees)
    except Exception as e:
        return render_template("error.html", erreur=str(e))


@projection_bp.route("/projection/actualiser", methods=["POST"])
def actualiser():
    """Supprime les indicateurs enregistrés pour la projection puis relance le calcul."""
    try:
        commune = request.form.get("commune")
        culture = request.form.get("culture")
        horizon = request.form.get("horizon")
        actualiser_indicateurs(commune, horizon)
        return redirect(url_for("projection.resultat", commune=commune, culture=culture, horizon=horizon))
    except Exception as e:
        return render_template("error.html", erreur=str(e))


@projection_bp.route("/projection/clear", methods=["POST"])
def clear():
    try:
        supprimer_indicateurs(proprietaire_courant())
        return redirect("/projection/historique")
    except Exception as e:
        return render_template("error.html", erreur=str(e))


@projection_bp.route("/projection/session/clear", methods=["POST"])
def clear_anonymous_session():
    """Nettoie immédiatement les recherches d'un visiteur qui quitte le site."""
    try:
        if not current_user.is_authenticated:
            supprimer_indicateurs(proprietaire_courant(), anonymes_seulement=True)
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"ok": False, "erreur": str(e)}), 500