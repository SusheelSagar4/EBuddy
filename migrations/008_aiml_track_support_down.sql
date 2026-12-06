-- Migration 008 (DOWN): revert 'aiml' from track_id CHECK constraints

DELETE FROM student.student_revision WHERE track_id = 'aiml';
ALTER TABLE student.student_revision DROP CONSTRAINT IF EXISTS student_revision_track_id_check;
ALTER TABLE student.student_revision ADD CONSTRAINT student_revision_track_id_check CHECK (track_id IN ('sde', 'da', 'upsc'));

DELETE FROM student.student_offer WHERE track_id = 'aiml';
ALTER TABLE student.student_offer DROP CONSTRAINT IF EXISTS student_offer_track_id_check;
ALTER TABLE student.student_offer ADD CONSTRAINT student_offer_track_id_check CHECK (track_id IN ('sde', 'da', 'upsc'));

DELETE FROM student.student_tier WHERE track_id = 'aiml';
ALTER TABLE student.student_tier DROP CONSTRAINT IF EXISTS student_tier_track_id_check;
ALTER TABLE student.student_tier ADD CONSTRAINT student_tier_track_id_check CHECK (track_id IN ('sde', 'da', 'upsc'));
