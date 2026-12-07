import hmac
import random
from functools import wraps

from flask import Blueprint, jsonify, render_template, request, url_for
from flask_login import login_required, current_user

from . import db

views = Blueprint("views", __name__)


TOPUP_CODES = {
    900: "hesibutter10",
    1800: "hesibutter20",
    4500: "hesibutter50",
    9200: "hesibuttersuper",
}

WIN_IMAGE = "you win.png"
LOSE_IMAGE = "you lose.png"

WIN_SOUNDS = [
    "win4.mp3",
    "won3.mp3",
    "won2.mp3",
    "won1.mp3",
]

LOSE_SOUNDS = [
    "lost1.mp3",
    "lost2.mp3",
    "lost3.mp3",
]

WIN_BASE_SOUND = "winningbg.mp3"
LOSE_BASE_SOUND = "losingbg.mp3"


@views.route("/")
def home():
    return render_template("home.html")


@views.route("/game")
@login_required
def game():
    return render_template("game.html", user=current_user)


def api_login_required(view):
    """Like @login_required, but answers with JSON instead of redirecting,
    so the page's JavaScript can tell the user has been logged out."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify(error="Please log in."), 401
        return view(*args, **kwargs)

    return wrapped


def roll_dice():
    return [random.randint(1, 6), random.randint(1, 6)]


def finish(dice, total, won):
    """Ends the round and saves the new balance."""
    user = current_user._get_current_object()
    winnings = user.bet * 2

    if won:
        user.balance += winnings
        popup_video = url_for("static", filename=WIN_IMAGE)
        popup_audio = url_for("static", filename=random.choice(WIN_SOUNDS))
        base_audio = url_for("static", filename=WIN_BASE_SOUND)
    else:
        popup_video = url_for("static", filename=LOSE_IMAGE)
        popup_audio = url_for("static", filename=random.choice(LOSE_SOUNDS))
        base_audio = url_for("static", filename=LOSE_BASE_SOUND)

    user.point = None
    db.session.commit()

    if won:
        return jsonify(
            dice=dice,
            total=total,
            status="won",
            winnings=winnings,
            balance=user.balance,
            popup_video=popup_video,
            popup_audio=popup_audio,
            base_audio=base_audio,
        )
    return jsonify(
        dice=dice,
        total=total,
        status="lost",
        balance=user.balance,
        popup_video=popup_video,
        popup_audio=popup_audio,
        base_audio=base_audio,
    )


@views.route("/api/balance")
@api_login_required
def api_balance():

    user = current_user
    return jsonify(
        balance=user.balance, active=user.point is not None, point=user.point
    )


@views.route("/api/topup", methods=["POST"])
@api_login_required
def api_topup():
    user = current_user._get_current_object()
    data = request.get_json(silent=True) or {}

    try:
        amount = int(data.get("amount"))
    except (TypeError, ValueError):
        return jsonify(error="Pick an amount."), 400

    if amount not in TOPUP_CODES:
        return jsonify(error="That isn't one of the amounts."), 400

    code = str(data.get("code", "")).strip()
    if not hmac.compare_digest(code.encode(), TOPUP_CODES[amount].encode()):
        return jsonify(error="dev code is wrong, pls contact dev"), 403

    user.balance += amount
    db.session.commit()
    return jsonify(balance=user.balance)


@views.route("/api/start", methods=["POST"])
@api_login_required
def api_start():
    user = current_user._get_current_object()
    data = request.get_json(silent=True) or {}

    if user.point is not None:
        return jsonify(error="Finish your current round first."), 400

    try:
        bet = int(data.get("bet"))
    except (TypeError, ValueError):
        return jsonify(error="Enter your bet as a whole number."), 400

    if bet <= 0:
        return jsonify(error="You have to bet more than 0."), 400

    if bet > user.balance:
        return jsonify(error=f"You only have {user.balance} points."), 400

    user.balance -= bet
    user.bet = bet
    user.point = None
    db.session.commit()

    dice = roll_dice()
    total = sum(dice)

    if total in (7, 11):
        return finish(dice, total, won=True)

    if total in (2, 3, 12):
        return finish(dice, total, won=False)

    user.point = total
    db.session.commit()
    return jsonify(
        dice=dice, total=total, status="point", point=total, balance=user.balance
    )


@views.route("/api/roll", methods=["POST"])
@api_login_required
def api_roll():
    user = current_user._get_current_object()

    if user.point is None:
        return jsonify(error="No game in progress. Place a bet first."), 400

    dice = roll_dice()
    total = sum(dice)

    if total == user.point:
        return finish(dice, total, won=True)

    if total == 7:
        return finish(dice, total, won=False)

    return jsonify(
        dice=dice,
        total=total,
        status="point",
        point=user.point,
        balance=user.balance,
    )
