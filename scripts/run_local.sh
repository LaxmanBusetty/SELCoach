#!/bin/bash
# Script to run the application locally

set -e

echo "🚀 Starting Teacher SEL Coach (Local Development)"
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "❌ .env file not found. Creating from template..."
    cp .env.sample .env
    echo "⚠️  Please edit .env and add your OPENAI_API_KEY"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source venv/bin/activate

# Check if dependencies are installed
if ! python -c "import fastapi" 2>/dev/null; then
    echo "📥 Installing dependencies..."
    pip install -e ".[dev]"
fi

# Check for PostgreSQL
if ! command -v psql &> /dev/null; then
    echo "⚠️  PostgreSQL client not found."
    echo ""
    echo "Options:"
    echo "1. Start database with Docker (recommended):"
    echo "   docker compose -f docker/docker-compose.yml up -d db"
    echo ""
    echo "2. Install PostgreSQL locally:"
    echo "   brew install postgresql@16"
    echo ""
    read -p "Do you want to start the database with Docker now? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        if command -v docker &> /dev/null; then
            echo "🐳 Starting PostgreSQL database..."
            docker compose -f docker/docker-compose.yml up -d db
            echo "⏳ Waiting for database to be ready..."
            sleep 5
        else
            echo "❌ Docker not found. Please install Docker or PostgreSQL."
            exit 1
        fi
    else
        echo "Please set up PostgreSQL and run this script again."
        exit 1
    fi
fi

# Check database connection
echo "🔍 Checking database connection..."
DB_DSN=$(grep DB_DSN .env | cut -d '=' -f2-)
DB_HOST=$(echo $DB_DSN | sed -n 's/.*@\([^:]*\):.*/\1/p')
DB_PORT=$(echo $DB_DSN | sed -n 's/.*:\([0-9]*\)\/.*/\1/p')
DB_USER=$(echo $DB_DSN | sed -n 's/.*:\/\/\([^:]*\):.*/\1/p')
DB_PASS=$(echo $DB_DSN | sed -n 's/.*:\/\/[^:]*:\([^@]*\)@.*/\1/p')
DB_NAME=$(echo $DB_DSN | sed -n 's/.*\/\([^?]*\).*/\1/p')

export PGPASSWORD="$DB_PASS"

if ! psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -c "SELECT 1;" &>/dev/null; then
    echo "❌ Cannot connect to database. Please ensure PostgreSQL is running."
    echo "   Connection string: $DB_DSN"
    exit 1
fi

echo "✅ Database connection successful!"

# Apply migrations
echo "📊 Applying database migrations..."
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -f db/migrations/0001_extensions.sql
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -f db/migrations/0002_schema.sql
psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -f db/migrations/0003_indexes.sql

echo "✅ Migrations applied!"

# Check if data is ingested
DOC_COUNT=$(psql -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" -d "$DB_NAME" -t -c "SELECT COUNT(*) FROM documents;" 2>/dev/null || echo "0")
DOC_COUNT=$(echo $DOC_COUNT | xargs)

if [ "$DOC_COUNT" -eq "0" ]; then
    echo "📚 No documents found in database."
    read -p "Do you want to ingest seed data now? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "📥 Ingesting seed data..."
        python -m rag.ingestion.ingest_cli --path data/teacher
    fi
else
    echo "✅ Found $DOC_COUNT documents in database"
fi

echo ""
echo "🎉 Setup complete!"
echo ""
echo "To start the API server, run:"
echo "  source venv/bin/activate"
echo "  uvicorn api.main:app --reload"
echo ""
echo "Or use this script to start it now:"
read -p "Start API server now? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🚀 Starting FastAPI server on http://localhost:8000"
    echo "📖 API docs: http://localhost:8000/docs"
    echo ""
    uvicorn api.main:app --reload
fi

