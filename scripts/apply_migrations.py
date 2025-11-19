#!/usr/bin/env python3
"""Apply database migrations using Python (no psql required)."""
import asyncio
import sys
from pathlib import Path

import psycopg
from api.config import settings


async def apply_migrations():
    """Apply all database migrations."""
    # Parse DSN
    dsn = settings.db_dsn.replace("postgresql+psycopg://", "postgresql://")
    
    try:
        print(f"Connecting to database...")
        conn = await psycopg.AsyncConnection.connect(dsn)
        
        migrations_dir = Path(__file__).parent.parent / "db" / "migrations"
        migrations = sorted(migrations_dir.glob("*.sql"))
        
        if not migrations:
            print("❌ No migration files found!")
            return False
        
        print(f"Found {len(migrations)} migration(s)")
        
        for migration_file in migrations:
            print(f"Applying {migration_file.name}...")
            sql = migration_file.read_text()
            
            # Execute migration
            async with conn.cursor() as cur:
                await cur.execute(sql)
            
            await conn.commit()
            print(f"✅ {migration_file.name} applied successfully")
        
        await conn.close()
        print("\n✅ All migrations applied successfully!")
        return True
        
    except psycopg.OperationalError as e:
        print(f"❌ Database connection error: {e}")
        print("\nMake sure:")
        print("1. PostgreSQL is running")
        print("2. Database 'seldb' exists")
        print("3. User 'seluser' with password 'selpass' exists")
        print("\nTo create database:")
        print("  createdb -U postgres seldb")
        print("  createuser -U postgres seluser")
        print("  psql -U postgres -d seldb -c \"ALTER USER seluser WITH PASSWORD 'selpass';\"")
        print("  psql -U postgres -d seldb -c \"GRANT ALL PRIVILEGES ON DATABASE seldb TO seluser;\"")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


if __name__ == "__main__":
    success = asyncio.run(apply_migrations())
    sys.exit(0 if success else 1)

