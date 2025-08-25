from flask import Flask, render_template, redirect, url_for, flash, request, abort, session
from config import Config
from models import db, User, Bug
from forms import RegistrationForm, LoginForm, BugForm
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from sqlalchemy import or_
from datetime import datetime

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = "login"   # redirects to /login when login_required
    login_manager.login_message_category = "info"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    @app.route("/")
    def index():
        last_title = session.get("last_bug_title")
        return render_template("index.html", last_title=last_title)

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for("my_bugs"))
        form = RegistrationForm()
        if form.validate_on_submit():
            # check uniqueness
            if User.query.filter(or_(User.username == form.username.data, User.email == form.email.data)).first():
                flash("Username or email already taken.", "warning")
                return redirect(url_for("register"))
            user = User(username=form.username.data, email=form.email.data)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            flash("Registration successful — please login.", "success")
            return redirect(url_for("login"))
        return render_template("register.html", form=form)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for("my_bugs"))
        form = LoginForm()
        if form.validate_on_submit():
            user = User.query.filter_by(email=form.email.data).first()
            if user and user.check_password(form.password.data):
                login_user(user)
                flash("Logged in successfully.", "success")
                next_page = request.args.get("next")
                return redirect(next_page or url_for("my_bugs"))
            flash("Invalid email or password.", "danger")
        return render_template("login.html", form=form)

    @app.route("/logout")
    @login_required
    def logout():
        logout_user()
        flash("Logged out.", "info")
        return redirect(url_for("login"))

    @app.route("/submit", methods=["GET", "POST"])
    @login_required
    def submit_bug():
        form = BugForm()
        if form.validate_on_submit():
            bug = Bug(
                title=form.title.data.strip(),
                description=form.description.data.strip() if form.description.data else None,
                status="Open",
                created_at=datetime.utcnow(),
                user_id=current_user.id
            )
            db.session.add(bug)
            db.session.commit()
            # store last submitted bug title in session
            session["last_bug_title"] = bug.title
            flash("Bug submitted — thank you!", "success")
            return redirect(url_for("my_bugs"))
        return render_template("submit_bug.html", form=form)

    @app.route("/my_bugs")
    @login_required
    def my_bugs():
        bugs = Bug.query.filter_by(user_id=current_user.id).order_by(Bug.created_at.desc()).all()
        return render_template("my_bugs.html", bugs=bugs)

    @app.route("/bug/<int:bug_id>")
    @login_required
    def bug_detail(bug_id):
        bug = Bug.query.get_or_404(bug_id)
        # ensure only owner can view their bug
        if bug.user_id != current_user.id:
            abort(403)
        return render_template("bug_detail.html", bug=bug)

    return app

if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        db.create_all()
    app.run(debug=True)
