# Database Migration Guide with Alembic

This guide explains how to use Alembic for database migrations in your FastAPI project.

## What is Alembic?

Alembic is a database migration tool for SQLAlchemy. It allows you to:
- Track database schema changes
- Generate migrations automatically from model changes
- Apply migrations safely
- Rollback migrations if needed
- Work with multiple database environments

## Setup

Alembic is already configured for this project. The configuration files are:
- `alembic.ini` - Main configuration file
- `migrations/env.py` - Environment configuration
- `migrations/versions/` - Directory containing migration files

## Basic Commands

### 1. Check Migration Status
```bash
alembic current
alembic history
```

### 2. Generate a New Migration
```bash
# Auto-generate from model changes
alembic revision --autogenerate -m "Description of changes"

# Create empty migration
alembic revision -m "Description of changes"
```

### 3. Apply Migrations
```bash
# Apply all pending migrations
alembic upgrade head

# Apply specific migration
alembic upgrade <revision_id>

# Apply one migration forward
alembic upgrade +1
```

### 4. Rollback Migrations
```bash
# Rollback one migration
alembic downgrade -1

# Rollback to specific revision
alembic downgrade <revision_id>

# Rollback all migrations
alembic downgrade base
```

### 5. View Migration Details
```bash
# Show SQL for a migration
alembic upgrade <revision_id> --sql

# Show current database state
alembic show <revision_id>
```

## Workflow

### Adding New Models
1. Create your SQLAlchemy model in the `models/` directory
2. Import the model in `models/__init__.py`
3. Generate migration: `alembic revision --autogenerate -m "Add new model"`
4. Review the generated migration file
5. Apply migration: `alembic upgrade head`

### Modifying Existing Models
1. Update your SQLAlchemy model
2. Generate migration: `alembic revision --autogenerate -m "Update model"`
3. Review and edit the migration if needed
4. Apply migration: `alembic upgrade head`

### Manual SQL Migrations
If you need to run custom SQL:
1. Create migration: `alembic revision -m "Custom SQL"`
2. Edit the migration file and add your SQL in the `upgrade()` function
3. Add rollback SQL in the `downgrade()` function
4. Apply migration: `alembic upgrade head`

## Migration File Structure

Each migration file contains:
- `revision` - Unique identifier for the migration
- `down_revision` - Reference to the previous migration
- `upgrade()` - Function that applies the migration
- `downgrade()` - Function that rolls back the migration

## Best Practices

1. **Always review auto-generated migrations** before applying them
2. **Test migrations** in development before applying to production
3. **Use descriptive migration names** that explain what the migration does
4. **Keep migrations small and focused** on a single change
5. **Never edit existing migration files** that have been applied to production
6. **Always include rollback logic** in the `downgrade()` function

## Environment Variables

Make sure your database connection is properly configured in your environment:
```bash
export DATABASE_URL="mysql+pymysql://root:root@localhost:3306/fastapi_tutorial"
```

## Troubleshooting

### Connection Issues
- Verify database is running
- Check database credentials
- Ensure database exists

### Migration Conflicts
- Check migration history: `alembic history`
- Verify current state: `alembic current`
- Use `alembic stamp` to mark migrations as applied without running them

### Model Import Issues
- Ensure all models are imported in `models/__init__.py`
- Check for circular imports
- Verify model definitions are correct

## Converting from SQL Files

If you have existing SQL migration files, you can convert them using the provided script:
```bash
python migrate_existing_sql.py
```

This will create Alembic migrations from your existing SQL files in the `DBScripts/up/` directory.

## Production Deployment

For production deployments:
1. Always backup your database before applying migrations
2. Test migrations on a staging environment first
3. Use `alembic upgrade head` to apply all pending migrations
4. Monitor the migration process and verify the results

## Useful Aliases

You can create aliases for common commands:
```bash
alias alembic-status="alembic current"
alias alembic-up="alembic upgrade head"
alias alembic-down="alembic downgrade -1"
alias alembic-gen="alembic revision --autogenerate -m"
```
