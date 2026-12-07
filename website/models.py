from . import db
from flask_login import UserMixin

START_BALANCE = 1000


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True)
    username = db.Column(db.String(150))
    password = db.Column(db.String(150))

    balance = db.Column(
        db.Integer,
        nullable=False,
        default=START_BALANCE,
        server_default=str(START_BALANCE),
    )
    bet = db.Column(db.Integer, nullable=False, default=0, server_default="0")
    point = db.Column(db.Integer, nullable=True)
