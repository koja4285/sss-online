#!/usr/bin/env python3
"""
Script to help convert existing SQL migration files to Alembic format.
This script reads your existing SQL files and creates corresponding Alembic migrations.
"""

import os
import re
from pathlib import Path


def read_sql_file(file_path):
    """Read SQL file content."""
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()


def extract_table_name(sql_content):
    """Extract table name from CREATE TABLE statement."""
    match = re.search(r"CREATE TABLE `?(\w+)`?", sql_content, re.IGNORECASE)
    return match.group(1) if match else None


def create_alembic_migration_from_sql(sql_file_path, migration_name):
    """Create an Alembic migration from SQL file."""
    sql_content = read_sql_file(sql_file_path)
    table_name = extract_table_name(sql_content)

    if not table_name:
        print(f"Could not extract table name from {sql_file_path}")
        return

    # Create migration content
    migration_content = f'''"""Migration from {os.path.basename(sql_file_path)}

Revision ID: {migration_name}
Revises: 
Create Date: 2025-08-18 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '{migration_name}'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # ### commands auto generated from SQL file ###
    op.execute("""{sql_content}""")
    # ### end Alembic commands ###


def downgrade() -> None:
    """Downgrade schema."""
    # ### commands auto generated from SQL file ###
    op.execute("DROP TABLE IF EXISTS `{table_name}`")
    # ### end Alembic commands ###
'''

    # Write migration file
    migration_file = f"migrations/versions/{migration_name}.py"
    with open(migration_file, "w", encoding="utf-8") as f:
        f.write(migration_content)

    print(f"Created migration: {migration_file}")


def main():
    """Main function to process SQL files."""
    sql_dir = Path("DBScripts/up")

    if not sql_dir.exists():
        print(f"SQL directory {sql_dir} not found!")
        return

    # Process each SQL file
    for sql_file in sql_dir.glob("*.sql"):
        if sql_file.name == "DBSchema.sql":
            # Skip the main schema file as we already have the initial migration
            continue

        # Create migration name from file name
        migration_name = f"migration_{sql_file.stem.lower()}"
        create_alembic_migration_from_sql(sql_file, migration_name)


if __name__ == "__main__":
    main()
