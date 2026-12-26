import hmac
import secrets

from flask import Flask, abort, render_template, request, session
from config import Config

Config.validate_environment()

from models.utilisateurConnecte import login_manager
from models.indicateurs_utils import corriger_par_anomalie
from controllers.accueil import accueil_bp
from controllers.projection import projection_bp
from controllers.utilisateur import utilisateur_bp

app = Flask(__name__)
app.secret_key = Config.get_secret_key()
app.config["PERMANENT_SESSION_LIFETIME"] = Config.ANONYMOUS_SESSION_TIMEOUT_MINUTES * 60

login_manager.init_app(app)
app.jinja_env.globals["corriger_par_anomalie"] = corriger_par_anomalie
login_manager.login_view = "utilisateur.formulaireUtilisateur"  # type: ignore
    
app.register_blueprint(accueil_bp)
app.register_blueprint(projection_bp)
app.register_blueprint(utilisateur_bp)


@app.context_processor
def inject_csrf_token():
    def csrf_token():
        token = session.get("csrf_token")
        if token is None:
            token = secrets.token_urlsafe(32)
            session["csrf_token"] = token
        return token

    return {"csrf_token": csrf_token}


@app.before_request
def protect_post_requests():
    if request.method != "POST":
        return None
    expected = session.get("csrf_token")
    received = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
    if not expected or not received or not hmac.compare_digest(expected, received):
        app.logger.warning("Requête POST rejetée : jeton CSRF invalide (%s)", request.path)
        abort(400, description="Jeton CSRF invalide")
    return None


@app.errorhandler(400)
def bad_request(_error):
    return render_template("error.html"), 400


@app.errorhandler(404)
def not_found(_error):
    return render_template("error.html"), 404


@app.errorhandler(500)
def internal_server_error(_error):
    app.logger.exception("Erreur interne non gérée")
    return render_template("error.html"), 500
    
if __name__ == "__main__":
    app.run(host='127.0.0.1', port=5000, debug=True)
