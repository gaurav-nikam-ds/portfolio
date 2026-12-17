"""Apply the versioned portfolio refresh without clearing existing user data."""
from app import create_app
from extensions import db
from content_refresh import refresh_content

def seed():
    app = create_app()
    with app.app_context():
        db.create_all()
        refresh_content()

if __name__ == '__main__':
    seed()
