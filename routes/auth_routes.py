import re
from flask import Blueprint, request, jsonify, render_template, redirect, url_for, current_app
from flask_login import login_user, logout_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

from extensions import db
from models import Admin

auth_bp = Blueprint("auth", __name__)

EMAIL_REGEX = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


def valid_email(email):
    return re.match(EMAIL_REGEX, email) is not None


def generate_reset_token(email):
    serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
    return serializer.dumps(email, salt="password-reset-salt")


def verify_reset_token(token, max_age=3600):
    serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
    return serializer.loads(token, salt="password-reset-salt", max_age=max_age)


@auth_bp.route("/")
def home():
    return redirect(url_for("auth.login_page"))


@auth_bp.route("/login", methods=["GET"])
def login_page():
    return render_template("login.html")


@auth_bp.route("/signup", methods=["GET"])
def signup_page():
    return render_template("signup.html")


@auth_bp.route("/dashboard", methods=["GET"])
@login_required
def dashboard():
    return render_template("dashboard.html")


@auth_bp.route("/api/signup", methods=["POST"])
def signup():
    data = request.get_json(silent=True) or request.form

    full_name = data.get("full_name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    confirm_password = data.get("confirm_password", "")

    if not full_name or not email or not password or not confirm_password:
        return jsonify({"success": False, "message": "All fields are required."}), 400

    if not valid_email(email):
        return jsonify({"success": False, "message": "Invalid email format."}), 400

    if len(password) < 8:
        return jsonify({"success": False, "message": "Password must be at least 8 characters."}), 400

    if password != confirm_password:
        return jsonify({"success": False, "message": "Password and confirm password must match."}), 400

    existing_admin = Admin.query.filter_by(email=email).first()
    if existing_admin:
        return jsonify({"success": False, "message": "Account already exists."}), 409

    admin = Admin(
        full_name=full_name,
        email=email,
        password_hash=generate_password_hash(password)
    )
    db.session.add(admin)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Account created successfully.",
        "redirect": url_for("auth.login_page")
    }), 201


@auth_bp.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or request.form

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    remember_me = str(data.get("remember_me", "")).lower() in ["true", "1", "on", "yes"]

    if not email or not password:
        return jsonify({"success": False, "message": "Invalid email or password"}), 401

    admin = Admin.query.filter_by(email=email).first()

    if not admin or not check_password_hash(admin.password_hash, password):
        return jsonify({"success": False, "message": "Invalid email or password"}), 401

    login_user(admin, remember=remember_me)

    return jsonify({
        "success": True,
        "message": "Login successful.",
        "redirect": url_for("auth.dashboard")
    }), 200


@auth_bp.route("/logout", methods=["GET", "POST"])
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login_page"))


@auth_bp.route("/api/forgot-password", methods=["POST"])
def forgot_password():
    data = request.get_json(silent=True) or request.form
    email = data.get("email", "").strip().lower()

    if email:
        admin = Admin.query.filter_by(email=email).first()
        if admin:
            token = generate_reset_token(admin.email)
            reset_link = url_for("auth.reset_password_page", token=token, _external=True)
            print("\n========== PASSWORD RESET LINK ==========")
            print(f"Email: {admin.email}")
            print(f"Reset Link: {reset_link}")
            print("Expires In: 1 hour")
            print("========================================\n")

    return jsonify({
        "success": True,
        "message": "If the email is registered, a password reset link has been generated."
    }), 200


@auth_bp.route("/reset-password/<token>", methods=["GET"])
def reset_password_page(token):
    try:
        email = verify_reset_token(token, max_age=3600)
        return jsonify({
            "success": True,
            "message": "Reset link is valid.",
            "email": email,
            "token": token
        }), 200
    except SignatureExpired:
        return jsonify({
            "success": False,
            "message": "This reset link has expired."
        }), 400
    except BadSignature:
        return jsonify({
            "success": False,
            "message": "Invalid reset link."
        }), 400


@auth_bp.route("/api/reset-password/<token>", methods=["POST"])
def reset_password(token):
    try:
        email = verify_reset_token(token, max_age=3600)
    except SignatureExpired:
        return jsonify({"success": False, "message": "This reset link has expired."}), 400
    except BadSignature:
        return jsonify({"success": False, "message": "Invalid reset link."}), 400

    data = request.get_json(silent=True) or request.form
    password = data.get("password", "")
    confirm_password = data.get("confirm_password", "")

    if not password or not confirm_password:
        return jsonify({"success": False, "message": "All fields are required."}), 400

    if len(password) < 8:
        return jsonify({"success": False, "message": "Password must be at least 8 characters."}), 400

    if password != confirm_password:
        return jsonify({"success": False, "message": "Password and confirm password must match."}), 400

    admin = Admin.query.filter_by(email=email).first()
    if not admin:
        return jsonify({"success": False, "message": "Invalid reset request."}), 400

    admin.password_hash = generate_password_hash(password)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Password reset successful.",
        "redirect": url_for("auth.login_page")
    }), 200