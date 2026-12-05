-- =============================================================================
-- Migration 005 (DOWN): Rollback Track/Domain-Scoped Adaptive Routing to SDE-only
-- =============================================================================

DROP INDEX IF EXISTS student.idx_student_offer_student_domain_status;

DELETE FROM student.student_revision WHERE domain <> 'sde';
DO $$
DECLARE
    pk_name TEXT;
BEGIN
    SELECT c.conname INTO pk_name
    FROM pg_constraint c
    JOIN pg_class t ON t.oid = c.conrelid
    JOIN pg_namespace n ON n.oid = t.relnamespace
    WHERE n.nspname = 'student' AND t.relname = 'student_revision' AND c.contype = 'p';
    IF pk_name IS NOT NULL THEN
        EXECUTE format('ALTER TABLE student.student_revision DROP CONSTRAINT %I', pk_name);
    END IF;
    ALTER TABLE student.student_revision DROP COLUMN IF EXISTS domain;
    ALTER TABLE student.student_revision ADD PRIMARY KEY (student_id, step_number);
END $$;

DELETE FROM student.student_offer WHERE domain <> 'sde';
ALTER TABLE student.student_offer DROP COLUMN IF EXISTS domain;

DELETE FROM student.student_tier WHERE domain <> 'sde';
DO $$
DECLARE
    pk_name TEXT;
BEGIN
    SELECT c.conname INTO pk_name
    FROM pg_constraint c
    JOIN pg_class t ON t.oid = c.conrelid
    JOIN pg_namespace n ON n.oid = t.relnamespace
    WHERE n.nspname = 'student' AND t.relname = 'student_tier' AND c.contype = 'p';
    IF pk_name IS NOT NULL THEN
        EXECUTE format('ALTER TABLE student.student_tier DROP CONSTRAINT %I', pk_name);
    END IF;
    ALTER TABLE student.student_tier DROP COLUMN IF EXISTS domain;
    ALTER TABLE student.student_tier ADD PRIMARY KEY (student_id);
END $$;
