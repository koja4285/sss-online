#!/usr/bin/env python3
"""
Quick setup script to create admin user.
This reads the DEFAULT_PASSWORD from your .env file.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.create_admin_user import create_admin_user

if __name__ == "__main__":
    print("🚀 Setting up admin user...")
    success = create_admin_user()

    if success:
        print("\n✅ Admin user setup complete!")
        print("You can now login with username 'admin' and your DEFAULT_PASSWORD")
    else:
        print("\n❌ Failed to setup admin user")
        sys.exit(1)

