from app import create_app
from models import db, User, Bug

app = create_app()

with app.app_context():
    db.create_all()
    if not User.query.filter_by(email="test@example.com").first():
        u = User(username="tester", email="test@example.com")
        u.set_password("password")
        db.session.add(u)
        db.session.commit()
        b = Bug(title="Sample bug: cannot login", description="Steps to reproduce: ...", user_id=u.id)
        db.session.add(b)
        db.session.commit()
        print("Seeded test user (test@example.com / password) and a sample bug.")
    else:
        print("Already seeded.")
