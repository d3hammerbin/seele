-- Seele Database Initialization Script
-- This script sets up the initial database structure and data

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Create custom types
CREATE TYPE user_role AS ENUM ('admin', 'operator', 'viewer');
CREATE TYPE user_status AS ENUM ('active', 'inactive', 'suspended');
CREATE TYPE server_status AS ENUM ('online', 'offline', 'maintenance', 'error');
CREATE TYPE resource_type AS ENUM ('cpu', 'memory', 'disk', 'network', 'custom');
CREATE TYPE alert_severity AS ENUM ('low', 'medium', 'high', 'critical');
CREATE TYPE alert_status AS ENUM ('open', 'acknowledged', 'resolved', 'closed');

-- Set timezone
SET timezone = 'UTC';

-- Create indexes for better performance
-- These will be created by Alembic migrations, but we ensure they exist

-- Log initial setup
INSERT INTO public.audit_log (action, details, created_at) 
VALUES ('database_init', 'Database initialized successfully', NOW())
ON CONFLICT DO NOTHING;

-- Create default admin user (will be handled by the application)
-- This is just a placeholder comment for documentation

COMMIT;