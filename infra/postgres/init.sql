-- Development login roles. Production injects passwords through its secret manager.
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'gittime_api') THEN
    CREATE ROLE gittime_api NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'gittime_ingest') THEN
    CREATE ROLE gittime_ingest NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'gittime_api_user') THEN
    CREATE ROLE gittime_api_user LOGIN PASSWORD 'gittime_api'
      NOSUPERUSER NOCREATEDB NOCREATEROLE INHERIT IN ROLE gittime_api;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'gittime_ingest_user') THEN
    CREATE ROLE gittime_ingest_user LOGIN PASSWORD 'gittime_ingest'
      NOSUPERUSER NOCREATEDB NOCREATEROLE INHERIT IN ROLE gittime_ingest;
  END IF;
END
$$;

GRANT CONNECT ON DATABASE gittime TO gittime_api, gittime_ingest;
GRANT USAGE ON SCHEMA public TO gittime_api, gittime_ingest;
