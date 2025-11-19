#!/bin/bash
# Start PostgreSQL database using Docker

set -e

echo "🐳 Starting PostgreSQL database with Docker..."
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker not found!"
    echo ""
    echo "Please install Docker Desktop:"
    echo "  1. Run: brew install --cask docker"
    echo "  2. Or download from: https://www.docker.com/products/docker-desktop/"
    echo "  3. Open Docker Desktop and wait for it to start"
    echo "  4. Then run this script again"
    exit 1
fi

# Check if Docker is running
if ! docker info &>/dev/null; then
    echo "❌ Docker is not running!"
    echo ""
    echo "Please:"
    echo "  1. Open Docker Desktop from Applications"
    echo "  2. Wait for the whale icon to appear in your menu bar"
    echo "  3. Then run this script again"
    exit 1
fi

echo "✅ Docker is running"
echo ""

# Navigate to project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"

# Start database
echo "🚀 Starting PostgreSQL database..."
docker compose -f docker/docker-compose.yml up -d db

# Wait for database to be ready
echo "⏳ Waiting for database to be ready..."
sleep 5

# Check if database is healthy
if docker compose -f docker/docker-compose.yml ps db | grep -q "healthy\|Up"; then
    echo "✅ Database is running!"
    echo ""
    echo "Connection details:"
    echo "  Host: localhost"
    echo "  Port: 5432"
    echo "  Database: seldb"
    echo "  User: seluser"
    echo "  Password: selpass"
    echo ""
    echo "Next steps:"
    echo "  1. Activate virtual environment: source venv/bin/activate"
    echo "  2. Apply migrations: python scripts/apply_migrations.py"
    echo "  3. Ingest data: python -m rag.ingestion.ingest_cli --path data/teacher"
    echo "  4. Start API: uvicorn api.main:app --reload"
else
    echo "⚠️  Database may still be starting. Check status with:"
    echo "   docker compose -f docker/docker-compose.yml ps"
fi

