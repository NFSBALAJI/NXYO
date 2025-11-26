-- PostgreSQL initialization script
-- This script runs when the PostgreSQL container is first created

-- Create database if it doesn't exist (usually created by POSTGRES_DB env var)
-- SELECT 'CREATE DATABASE nyxo_db' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'nyxo_db')\gexec

-- Connect to the database
\c nyxo_db;

-- Enable necessary extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Note: Tables will be created by the application on startup via create_tables()
-- This script can be used for any pre-migration setup if needed




