from flask import render_template, Blueprint
from models.sources import (get_sources_data, get_technologies_data)

accueil_bp = Blueprint('accueil', __name__)

@accueil_bp.route("/")
def index():
    return render_template("accueil/accueil.html")

@accueil_bp.route("/apropos")
def apropos():
    return render_template("accueil/apropos.html",
                           sources=get_sources_data(), technologies=get_technologies_data(),)

@accueil_bp.route("/mentionlegal")
def mentionlegal():
    return render_template("accueil/mentionlegal.html")