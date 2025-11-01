#!/usr/bin/env python3
"""Script to set up PostgreSQL database for MCP Framework."""

import sys
import logging
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import psycopg2
from psycopg2 import sql
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import yaml

# Load environment variables
try:
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent / '.env'
    load_dotenv(dotenv_path=env_path)
except ImportError:
    pass

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_config():
    """Load configuration from config.yaml."""
    config_path = Path(__file__).parent.parent / 'config.yaml'
    with open(config_path) as f:
        return yaml.safe_load(f)


def create_database(config):
    """Create the MCP Framework database if it doesn't exist."""
    import os
    db_config = config['database']

    logger.info("=" * 60)
    logger.info("MCP Framework - Database Setup")
    logger.info("=" * 60)

    # Connect to PostgreSQL server (default postgres database)
    logger.info("\n1. Connecting to PostgreSQL server...")

    # Get password from environment variable if not in config
    password = db_config.get('password') or os.getenv('POSTGRES_PASSWORD', '')

    try:
        conn = psycopg2.connect(
            host=db_config['host'],
            port=db_config['port'],
            user=db_config['user'],
            password=password,
            database='postgres'
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        logger.info("✓ Connected to PostgreSQL server")
        
        # Check if database exists
        db_name = db_config['database']
        cursor.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (db_name,)
        )
        
        if cursor.fetchone():
            logger.info(f"✓ Database '{db_name}' already exists")
        else:
            # Create database
            logger.info(f"\n2. Creating database '{db_name}'...")
            cursor.execute(
                sql.SQL("CREATE DATABASE {}").format(
                    sql.Identifier(db_name)
                )
            )
            logger.info(f"✓ Database '{db_name}' created successfully")
        
        cursor.close()
        conn.close()
        
        return True
        
    except psycopg2.Error as e:
        logger.error(f"❌ Database connection failed: {e}")
        logger.error("\nTroubleshooting:")
        logger.error("1. Make sure PostgreSQL is running:")
        logger.error("   - Windows: Check Services for 'postgresql'")
        logger.error("   - Mac: brew services list")
        logger.error("   - Linux: sudo systemctl status postgresql")
        logger.error("2. Check your credentials in config.yaml")
        logger.error("3. Ensure PostgreSQL is listening on the correct port")
        return False


def create_tables(config):
    """Create tables for query logging and analytics."""
    import os
    db_config = config['database']

    logger.info("\n3. Creating tables...")

    # Get password from environment variable if not in config
    password = db_config.get('password') or os.getenv('POSTGRES_PASSWORD', '')

    try:
        conn = psycopg2.connect(
            host=db_config['host'],
            port=db_config['port'],
            user=db_config['user'],
            password=password,
            database=db_config['database']
        )
        cursor = conn.cursor()
        
        # Create query_logs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS query_logs (
                id SERIAL PRIMARY KEY,
                request_id VARCHAR(255) UNIQUE NOT NULL,
                query TEXT NOT NULL,
                intent VARCHAR(50),
                framework VARCHAR(100),
                language VARCHAR(50),
                focus_areas TEXT[],
                complexity VARCHAR(20),
                rules_matched INTEGER,
                rules_included TEXT[],
                gates_applied TEXT[],
                gate_violations TEXT[],
                total_tokens INTEGER,
                response_time_ms INTEGER,
                cache_hit BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                metadata JSONB
            )
        """)
        
        logger.info("✓ Created table: query_logs")
        
        # Create indexes for better query performance
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_query_logs_created_at 
            ON query_logs(created_at DESC)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_query_logs_framework 
            ON query_logs(framework)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_query_logs_intent 
            ON query_logs(intent)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_query_logs_cache_hit 
            ON query_logs(cache_hit)
        """)
        
        logger.info("✓ Created indexes for query_logs")
        
        # Create analytics view
        cursor.execute("""
            CREATE OR REPLACE VIEW query_analytics AS
            SELECT 
                DATE(created_at) as date,
                COUNT(*) as total_queries,
                COUNT(*) FILTER (WHERE cache_hit = true) as cache_hits,
                ROUND(AVG(response_time_ms)::numeric, 2) as avg_response_time_ms,
                ROUND(AVG(total_tokens)::numeric, 2) as avg_tokens,
                ROUND(AVG(rules_matched)::numeric, 2) as avg_rules_matched,
                framework,
                intent
            FROM query_logs
            GROUP BY DATE(created_at), framework, intent
            ORDER BY date DESC
        """)
        
        logger.info("✓ Created view: query_analytics")
        
        # Create feedback table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id SERIAL PRIMARY KEY,
                request_id VARCHAR(255) REFERENCES query_logs(request_id),
                rating INTEGER CHECK (rating >= 1 AND rating <= 5),
                feedback_text TEXT,
                helpful BOOLEAN,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        logger.info("✓ Created table: feedback")
        
        # Commit changes
        conn.commit()
        cursor.close()
        conn.close()
        
        return True
        
    except psycopg2.Error as e:
        logger.error(f"❌ Table creation failed: {e}")
        return False


def verify_setup(config):
    """Verify database setup."""
    db_config = config['database']
    
    logger.info("\n4. Verifying setup...")
    
    try:
        conn = psycopg2.connect(
            host=db_config['host'],
            port=db_config['port'],
            user=db_config['user'],
            password=db_config.get('password', ''),
            database=db_config['database']
        )
        cursor = conn.cursor()
        
        # Check tables
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name
        """)
        
        tables = [row[0] for row in cursor.fetchall()]
        logger.info(f"\nTables created: {', '.join(tables)}")
        
        # Check views
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.views 
            WHERE table_schema = 'public'
            ORDER BY table_name
        """)
        
        views = [row[0] for row in cursor.fetchall()]
        logger.info(f"Views created: {', '.join(views)}")
        
        # Test insert
        cursor.execute("""
            INSERT INTO query_logs 
            (request_id, query, intent, framework, language, rules_matched, total_tokens, response_time_ms)
            VALUES 
            ('test-setup', 'Test query', 'create', 'fastapi', 'python', 5, 1000, 250)
            ON CONFLICT (request_id) DO NOTHING
        """)
        
        conn.commit()
        logger.info("✓ Test insert successful")
        
        # Get row count
        cursor.execute("SELECT COUNT(*) FROM query_logs")
        count = cursor.fetchone()[0]
        logger.info(f"✓ Current query logs: {count}")
        
        cursor.close()
        conn.close()
        
        return True
        
    except psycopg2.Error as e:
        logger.error(f"❌ Verification failed: {e}")
        return False


def main():
    """Main setup function."""
    try:
        # Load configuration
        config = load_config()
        
        # Create database
        if not create_database(config):
            return 1
        
        # Create tables
        if not create_tables(config):
            return 1
        
        # Verify setup
        if not verify_setup(config):
            return 1
        
        # Success
        logger.info("\n" + "=" * 60)
        logger.info("✓ Database Setup Complete!")
        logger.info("=" * 60)
        logger.info("\nDatabase is ready for use.")
        logger.info(f"Database: {config['database']['database']}")
        logger.info(f"Host: {config['database']['host']}")
        logger.info(f"Port: {config['database']['port']}")
        logger.info("\nYou can now run the MCP Framework with database logging enabled.")
        logger.info("=" * 60)
        
        return 0
        
    except Exception as e:
        logger.error(f"\n❌ Unexpected error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        logger.info("\n\nSetup cancelled by user")
        sys.exit(1)

