#!/bin/bash
# Setup PostgreSQL locally without Docker

set -e

echo "🐘 Setting up PostgreSQL locally..."

# Check if Homebrew is installed
if ! command -v brew &> /dev/null; then
    echo "❌ Homebrew not found. Install from https://brew.sh"
    exit 1
fi

# Install PostgreSQL
if ! brew list postgresql@16 &>/dev/null; then
    echo "📦 Installing PostgreSQL 16..."
    brew install postgresql@16
    echo "✅ PostgreSQL installed"
else
    echo "✅ PostgreSQL already installed"
fi

# Start PostgreSQL service
echo "🚀 Starting PostgreSQL service..."
brew services start postgresql@16

# Wait for PostgreSQL to be ready
echo "⏳ Waiting for PostgreSQL to start..."
sleep 3

# Create database and user
echo "📊 Creating database and user..."

# Check if database exists
if psql -U $(whoami) -lqt | cut -d \| -f 1 | grep -qw seldb; then
    echo "⚠️  Database 'seldb' already exists"
else
    createdb seldb
    echo "✅ Database 'seldb' created"
fi

# Create user if it doesn't exist
if psql -U $(whoami) -d seldb -tc "SELECT 1 FROM pg_user WHERE usename = 'seluser'" | grep -q 1; then
    echo "⚠️  User 'seluser' already exists"
else
    createuser seluser
    echo "✅ User 'seluser' created"
fi

# Set password and permissions
psql -U $(whoami) -d seldb <<EOF
ALTER USER seluser WITH PASSWORD 'selpass';
GRANT ALL PRIVILEGES ON DATABASE seldb TO seluser;
\q
EOF

echo "✅ Database setup complete!"
echo ""
echo "Connection details:"
echo "  Host: localhost"
echo "  Port: 5432"
echo "  Database: seldb"
echo "  User: seluser"
echo "  Password: selpass"
echo ""
echo "Your .env file should have:"
echo "  DB_DSN=postgresql+psycopg://seluser:selpass@localhost:5432/seldb"

