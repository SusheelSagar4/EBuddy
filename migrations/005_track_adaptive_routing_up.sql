-- =============================================================================
-- Migration 005 (UP): Track/Domain-Scoped Adaptive Routing (SDE + AI/ML)
-- Idempotent so both upgraded 004 DBs and fresh init.sql DBs succeed cleanly.
-- =============================================================================

ALTER TABLE student.student_tier
    ADD COLUMN IF NOT EXISTS domain VARCHAR(50) NOT NULL DEFAULT 'sde';

DO $$
DECLARE
    pk_name TEXT;
    pk_cols TEXT[];
BEGIN
    SELECT c.conname,
           ARRAY(
               SELECT a.attname
               FROM unnest(c.conkey) WITH ORDINALITY AS u(attnum, ord)
               JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = u.attnum
               ORDER BY u.ord
           )
    INTO pk_name, pk_cols
    FROM pg_constraint c
    JOIN pg_class t ON t.oid = c.conrelid
    JOIN pg_namespace n ON n.oid = t.relnamespace
    WHERE n.nspname = 'student' AND t.relname = 'student_tier' AND c.contype = 'p';

    IF pk_name IS NOT NULL AND pk_cols <> ARRAY['student_id', 'domain'] THEN
        EXECUTE format('ALTER TABLE student.student_tier DROP CONSTRAINT %I', pk_name);
        ALTER TABLE student.student_tier ADD PRIMARY KEY (student_id, domain);
    ELSIF pk_name IS NULL THEN
        ALTER TABLE student.student_tier ADD PRIMARY KEY (student_id, domain);
    END IF;
END $$;

ALTER TABLE student.student_offer
    ADD COLUMN IF NOT EXISTS domain VARCHAR(50) NOT NULL DEFAULT 'sde';

CREATE INDEX IF NOT EXISTS idx_student_offer_student_domain_status
    ON student.student_offer (student_id, domain, status);

ALTER TABLE student.student_revision
    ADD COLUMN IF NOT EXISTS domain VARCHAR(50) NOT NULL DEFAULT 'sde';

DO $$
DECLARE
    pk_name TEXT;
    pk_cols TEXT[];
BEGIN
    SELECT c.conname,
           ARRAY(
               SELECT a.attname
               FROM unnest(c.conkey) WITH ORDINALITY AS u(attnum, ord)
               JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = u.attnum
               ORDER BY u.ord
           )
    INTO pk_name, pk_cols
    FROM pg_constraint c
    JOIN pg_class t ON t.oid = c.conrelid
    JOIN pg_namespace n ON n.oid = t.relnamespace
    WHERE n.nspname = 'student' AND t.relname = 'student_revision' AND c.contype = 'p';

    IF pk_name IS NOT NULL AND pk_cols <> ARRAY['student_id', 'domain', 'step_number'] THEN
        EXECUTE format('ALTER TABLE student.student_revision DROP CONSTRAINT %I', pk_name);
        ALTER TABLE student.student_revision ADD PRIMARY KEY (student_id, domain, step_number);
    ELSIF pk_name IS NULL THEN
        ALTER TABLE student.student_revision ADD PRIMARY KEY (student_id, domain, step_number);
    END IF;
END $$;
