-- Persist the class shown and filtered by the admin UI.
ALTER TABLE t_students
    ADD COLUMN class_no VARCHAR(32) NULL COMMENT '班级，如：1班' AFTER grade;

CREATE INDEX idx_students_class_no ON t_students(class_no);
