from flask import render_template, Blueprint

accueil_bp = Blueprint('accueil', __name__)

@accueil_bp.route("/")
def index():
    return render_template("accueil.html")

@accueil_bp.route("/projection")
def projection():
    return render_template("projection.html")