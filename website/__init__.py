from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from sqlalchemy import inspect, text

db = SQLAlchemy()
DB_NAME = "database.db"


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "k8Xp2vQ9mTz4Lw7RnB3yHd6Jf1Sg5Ac0"
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_NAME}"
    db.init_app(app)

    from .views import views
    from .auth import bp as auth

    app.register_blueprint(views, url_prefix="/")
    app.register_blueprint(auth, url_prefix="/")

    from .models import User

    create_database(app)

    login_manager = LoginManager()
    login_manager.login_view = "auth.login"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(id):
        return User.query.get(int(id))

    return app


def create_database(app):
    from .models import START_BALANCE

    with app.app_context():
        db.create_all()
        existing = {col["name"] for col in inspect(db.engine).get_columns("user")}
        new_columns = {
            "balance": f"INTEGER NOT NULL DEFAULT {START_BALANCE}",
            "bet": "INTEGER NOT NULL DEFAULT 0",
            "point": "INTEGER",
        }
        for name, definition in new_columns.items():
            if name not in existing:
                db.session.execute(
                    text(f'ALTER TABLE "user" ADD COLUMN {name} {definition}')
                )
                print(f"Added column: {name}")
        db.session.commit()
