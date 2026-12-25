from flask import Flask
from models.utilisateurConnecte import login_manager
from models.indicateurs_utils import corriger_par_anomalie
from controllers.accueil import accueil_bp
from controllers.projection import projection_bp
from controllers.utilisateur import utilisateur_bp
from config import Config

app = Flask(__name__)
app.secret_key = Config.get_secret_key()
app.config["PERMANENT_SESSION_LIFETIME"] = Config.ANONYMOUS_SESSION_TIMEOUT_MINUTES * 60

login_manager.init_app(app)
app.jinja_env.globals["corriger_par_anomalie"] = corriger_par_anomalie
login_manager.login_view = "utilisateur.formulaireUtilisateur"  # type: ignore
    
app.register_blueprint(accueil_bp)
app.register_blueprint(projection_bp)
app.register_blueprint(utilisateur_bp)
    
if __name__ == "__main__":
    app.run(host='127.0.0.1', port=5000, debug=True)