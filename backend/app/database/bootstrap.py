"""Initialize fixed roles/categories; optionally provision the first administrator via stdin."""
import argparse
import getpass
from sqlalchemy import select
from app.database.session import SessionLocal
from app.models.entities import Role, FeedbackCategory, User, SystemSetting
from app.core.security import hash_password

CATEGORIES = ["Teaching quality", "Course organization", "Communication", "Assessment fairness", "Course materials"]


def bootstrap(db):
    for role in ("student", "teacher", "admin"):
        if not db.scalar(select(Role).where(Role.name == role)):
            db.add(Role(name=role))
    for category in CATEGORIES:
        if not db.scalar(select(FeedbackCategory).where(FeedbackCategory.name == category)):
            db.add(FeedbackCategory(name=category))
    if not db.get(SystemSetting, "policy"):
        db.add(SystemSetting(key="policy", value={"feedback_edit_days": 7, "moderation_required": False, "ai_minimum_feedback": 3}))
    db.commit()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--admin-email")
    parser.add_argument("--admin-name", default="University Administrator")
    args = parser.parse_args()
    with SessionLocal() as db:
        bootstrap(db)
        if args.admin_email:
            from pydantic import TypeAdapter, EmailStr
            email = str(TypeAdapter(EmailStr).validate_python(args.admin_email)).lower()
            if db.scalar(select(User).where(User.email == email)):
                raise SystemExit("An account with this email already exists; it was not changed")
            password = getpass.getpass("New administrator password (12+ characters): ")
            if len(password) < 12 or len(password) > 128:
                raise SystemExit("Password must contain 12–128 characters")
            role = db.scalar(select(Role).where(Role.name == "admin"))
            db.add(User(email=email, name=args.admin_name, password_hash=hash_password(password), role_id=role.id))
            db.commit()
            print("Administrator created")
        else:
            print("Roles, categories and policy initialized")


if __name__ == "__main__":
    main()
