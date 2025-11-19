# Quick Start Guide

## Problem: Docker Not Found

If you see `command not found: docker`, you have two options:

## Option 1: Install Docker (Recommended)

**Install Docker Desktop:**
```bash
# Using Homebrew
brew install --cask docker

# Or download from: https://www.docker.com/products/docker-desktop/
```

After installation:
1. Open Docker Desktop app
2. Wait for it to start (whale icon in menu bar)
3. Then run: `docker compose -f docker/docker-compose.yml up -d db`

## Option 2: Use Local PostgreSQL (No Docker)

**Install and setup PostgreSQL:**
```bash
# Install PostgreSQL
brew install postgresql@16

# Run setup script
./scripts/setup_local_db.sh
```

This will:
- Install PostgreSQL 16
- Create database `seldb`
- Create user `seluser` with password `selpass`
- Start PostgreSQL service

**Then continue with:**
```bash
# Activate virtual environment
source venv/bin/activate

# Apply migrations
python scripts/apply_migrations.py

# Ingest data
python -m rag.ingestion.ingest_cli --path data/teacher

# Start API
uvicorn api.main:app --reload
```

## Verify Setup

**Check database connection:**
```bash
# If using Docker:
docker compose -f docker/docker-compose.yml ps

# If using local PostgreSQL:
psql -U seluser -d seldb -c "SELECT version();"
```

## Common Issues

**Issue: "command not found: docker"**
- Solution: Install Docker (Option 1) or use local PostgreSQL (Option 2)

**Issue: "could not connect to server"**
- Solution: Make sure PostgreSQL is running
  - Docker: `docker compose -f docker/docker-compose.yml up -d db`
  - Local: `brew services start postgresql@16`

**Issue: "database does not exist"**
- Solution: Run `./scripts/setup_local_db.sh` or create manually:
  ```bash
  createdb seldb
  createuser seluser
  ```

