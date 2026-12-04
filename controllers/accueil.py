from flask import render_template, Blueprint

accueil_bp = Blueprint('accueil', __name__)
apropos_bp = Blueprint('apropos', __name__)

@accueil_bp.route("/")
def index():
    return render_template("accueil.html")

@apropos_bp.route("/apropos")
def apropos():
    return render_template("apropos.html")