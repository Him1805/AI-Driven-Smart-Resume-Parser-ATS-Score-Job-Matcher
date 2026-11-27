from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
from app import db, bcrypt
from app.models.user import User
from app.utils.validators import validate_email, validate_password_strength

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        target_role = request.form.get("target_role", "").strip()

        # Validation
        errors = []
        if not full_name or len(full_name) < 2:
            errors.append("Full name must be at least 2 characters.")
        if not validate_email(email):
            errors.append("Invalid email address.")
        valid_pw, pw_msg = validate_password_strength(password)
        if not valid_pw:
            errors.append(pw_msg)
        if password != confirm_password:
            errors.append("Passwords do not match.")
        if User.query.filter_by(email=email).first():
            errors.append("An account with this email already exists.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template(
                "auth/register.html",
                full_name=full_name, email=email, target_role=target_role,
            )

        hashed_pw = bcrypt.generate_password_hash(password).decode("utf-8")
        user = User(
            full_name=full_name,
            email=email,
            password_hash=hashed_pw,
            target_role=target_role or None,
        )
        db.session.add(user)
        db.session.commit()

        flash("Account created successfully! Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = request.form.get("remember_me") == "on"

        user = User.query.filter_by(email=email).first()

        if user and bcrypt.check_password_hash(user.password_hash, password):
            login_user(user, remember=remember)
            next_page = request.args.get("next")
            flash(f"Welcome back, {user.full_name}!", "success")
            return redirect(next_page or url_for("main.dashboard"))
        else:
            flash("Invalid email or password.", "danger")

    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        current_user.full_name = request.form.get("full_name", current_user.full_name).strip()
        current_user.phone = request.form.get("phone", "").strip() or None
        current_user.target_role = request.form.get("target_role", "").strip() or None
        exp_str = request.form.get("experience_years", "0").strip()
        try:
            current_user.experience_years = float(exp_str)
        except ValueError:
            current_user.experience_years = 0.0

        new_password = request.form.get("new_password", "").strip()
        if new_password:
            valid_pw, pw_msg = validate_password_strength(new_password)
            if not valid_pw:
                flash(pw_msg, "danger")
                return render_template("auth/profile.html")
            current_user.password_hash = bcrypt.generate_password_hash(new_password).decode("utf-8")

        db.session.commit()
        flash("Profile updated successfully.", "success")

    return render_template("auth/profile.html")
