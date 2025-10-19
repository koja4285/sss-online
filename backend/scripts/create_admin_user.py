#!/usr/bin/env python3
"""
Development script to create an admin user with properly hashed password.
This script should ONLY be used in development environments.

Usage:
    python scripts/create_admin_user.py
    python scripts/create_admin_user.py --username custom_admin --password custom_pass
"""

import argparse
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from auth.hash import hash_password
from config import settings
from db import SessionLocal
from models.user import Role, User
from sqlalchemy.orm import Session


def create_admin_user(
    username="admin", password=None, real_name="Admin User", email="admin@example.com"
):
    """Create an admin user with hashed password"""

    # Use DEFAULT_PASSWORD from config if no password provided
    if password is None:
        password = settings.default_password

    db = SessionLocal()
    try:
        # Check if user already exists
        existing_user = db.query(User).filter(User.username == username).first()
        if existing_user:
            print(f"❌ User '{username}' already exists!")
            return False

        # Create new admin user
        hashed_pwd = hash_password(password)

        new_user = User(
            username=username,
            password=hashed_pwd.decode("utf-8"),  # Convert bytes to string
            real_name=real_name,
            role=Role.admin.value,
            school="Admin",
            grade=12,
            email=email,
        )

        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        print(f"✅ Admin user created successfully!")
        print(f"Username: {username}")
        print(f"Password: {password}")
        print(f"Role: Admin")
        print(f"Email: {email}")

        return True

    except Exception as e:
        print(f"❌ Error creating admin user: {e}")
        db.rollback()
        return False
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description="Create an admin user for development")
    parser.add_argument(
        "--username", default="admin", help="Admin username (default: admin)"
    )
    parser.add_argument(
        "--password",
        help="Admin password (uses DEFAULT_PASSWORD from config if not provided)",
    )
    parser.add_argument(
        "--real-name", default="Admin User", help="Real name (default: Admin User)"
    )
    parser.add_argument(
        "--email",
        default="admin@example.com",
        help="Email (default: admin@example.com)",
    )

    args = parser.parse_args()

    print("Creating admin user...")
    success = create_admin_user(
        username=args.username,
        password=args.password,
        real_name=args.real_name,
        email=args.email,
    )

    if success:
        print("\n🔐 You can now login with these credentials!")
    else:
        print("\n❌ Failed to create admin user")
        sys.exit(1)


if __name__ == "__main__":
    main()

