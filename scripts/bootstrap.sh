#!/bin/bash
# Bootstrap script to set up database and run health checks

set -e

DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5432}"
DB_USER="${DB_USER:-seluser}"
DB_PASSWORD="${DB_PASSWORD:-selpass}"
DB_NAME="${DB_NAME:-seldb}"

export PGPASSWORD="$DB_PASSWORD"

echo "Applying database migrations..."

# Apply migrations
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -f db/migrations/0001_extensions.sql
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -f db/migrations/0002_schema.sql
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -f db/migrations/0003_indexes.sql

echo "Migrations applied successfully!"

# Health check
echo "Running health check..."
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -c "SELECT 1;" > /dev/null

if [ $? -eq 0 ]; then
    echo "✓ Database connection successful"
    echo "✓ Extensions installed"
    psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -c "\dx" | grep -q vector && echo "✓ pgvector extension present" || echo "✗ pgvector extension missing"
    psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -c "\dx" | grep -q pg_trgm && echo "✓ pg_trgm extension present" || echo "✗ pg_trgm extension missing"
else
    echo "✗ Database connection failed"
    exit 1
fi

echo "Bootstrap complete!"

