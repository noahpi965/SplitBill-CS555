import os

from flask import Flask
from flask_cors import CORS

from extensions import db


def create_app(testing=False):
    """Application factory — supports production and test modes."""
    app = Flask(__name__)

    if testing:
        app.config["TESTING"] = True
        app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    else:
        # DATABASE_URL lets you point at a throw-away database (e.g. for demos).
        app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///splitbill.db")

    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    CORS(app, expose_headers=["Content-Disposition"])
    db.init_app(app)

    # Register models so SQLAlchemy can create tables
    import models  # noqa: F401

    app.config["SECRET_KEY"] = "splitbill-dev-secret"

    # Register route blueprints
    from routes.bills   import bills_bp
    from routes.reports import reports_bp
    from routes.auth    import auth_bp
    from routes.groups  import groups_bp
    app.register_blueprint(bills_bp,   url_prefix="/api")
    app.register_blueprint(reports_bp, url_prefix="/api")
    app.register_blueprint(auth_bp,    url_prefix="/api")
    app.register_blueprint(groups_bp,  url_prefix="/api")

    # Sprint 4
    from routes.social        import social_bp
    from routes.payments      import payments_bp
    from routes.chat          import chat_bp
    from routes.comments      import comments_bp
    from routes.notifications import notifications_bp
    from routes.analytics     import analytics_bp
    from routes.export        import export_bp
    for bp in (social_bp, payments_bp, chat_bp, comments_bp,
               notifications_bp, analytics_bp, export_bp):
        app.register_blueprint(bp, url_prefix="/api")

    with app.app_context():
        db.create_all()

    return app


if __name__ == "__main__":
    app = create_app()
    # Port 5000 taken by the macOS AirPlay Receiver.
    app.run(debug=True, port=5001)
