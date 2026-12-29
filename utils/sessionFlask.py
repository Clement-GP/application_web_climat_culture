from flask import session
import uuid

class SessionFlask():
    
    @classmethod
    def getSessionID(cls) -> str:
        """Identifiant du visiteur, créé au 1er passage et conservé dans le cookie de session."""
        session.permanent = True
        if "sid" not in session:
            session["sid"] = uuid.uuid4().hex
        return session["sid"]
    