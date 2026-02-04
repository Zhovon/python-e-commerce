from app import app, db, User

def create_admin():
    with app.app_context():
        # Check if admin exists
        admin = User.query.filter_by(email='admin@example.com').first()
        if not admin:
            admin = User(username='admin', email='admin@example.com', is_admin=True)
            admin.set_password('admin')
            db.session.add(admin)
            db.session.commit()
            print("Admin user created: admin@example.com / admin")
        else:
            print("Admin user already exists.")
            # Ensure is_admin is true
            if not admin.is_admin:
                admin.is_admin = True
                db.session.commit()
                print("Updated existing user to admin.")

if __name__ == '__main__':
    create_admin()
