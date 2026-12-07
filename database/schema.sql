CREATE TABLE auth_attempts (
	key VARCHAR(64) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id)
);

CREATE INDEX ix_auth_attempts_key ON auth_attempts (key);

CREATE INDEX ix_auth_attempts_created_at ON auth_attempts (created_at);

CREATE TABLE faculties (
	name VARCHAR(150) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);

CREATE INDEX ix_faculties_created_at ON faculties (created_at);

CREATE TABLE feedback_categories (
	name VARCHAR(100) NOT NULL, 
	description TEXT NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name)
);

CREATE INDEX ix_feedback_categories_created_at ON feedback_categories (created_at);

CREATE TABLE roles (
	name VARCHAR(20) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (name IN ('student','teacher','admin')), 
	UNIQUE (name)
);

CREATE INDEX ix_roles_created_at ON roles (created_at);

CREATE TABLE semesters (
	name VARCHAR(100) NOT NULL, 
	starts_on DATE NOT NULL, 
	ends_on DATE NOT NULL, 
	enrollment_open BOOLEAN NOT NULL, 
	feedback_open BOOLEAN NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (ends_on >= starts_on), 
	UNIQUE (name)
);

CREATE INDEX ix_semesters_created_at ON semesters (created_at);

CREATE TABLE system_settings (
	key VARCHAR(100) NOT NULL, 
	value JSON NOT NULL, 
	PRIMARY KEY (key)
);

CREATE TABLE departments (
	name VARCHAR(150) NOT NULL, 
	faculty_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (name), 
	FOREIGN KEY(faculty_id) REFERENCES faculties (id)
);

CREATE INDEX ix_departments_faculty_id ON departments (faculty_id);

CREATE INDEX ix_departments_created_at ON departments (created_at);

CREATE TABLE users (
	email VARCHAR(254) NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	password_hash TEXT NOT NULL, 
	role_id VARCHAR(36) NOT NULL, 
	active BOOLEAN NOT NULL, 
	bio TEXT NOT NULL, 
	language VARCHAR(5) NOT NULL, 
	theme VARCHAR(10) NOT NULL, 
	is_seed BOOLEAN NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (theme IN ('light','dark','system')), 
	CHECK (language IN ('en','ru','kk')), 
	FOREIGN KEY(role_id) REFERENCES roles (id)
);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE INDEX ix_users_created_at ON users (created_at);

CREATE INDEX ix_users_role_id ON users (role_id);

CREATE TABLE audit_logs (
	actor_id VARCHAR(36), 
	action VARCHAR(100) NOT NULL, 
	entity VARCHAR(50) NOT NULL, 
	entity_id VARCHAR(100) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(actor_id) REFERENCES users (id)
);

CREATE INDEX ix_audit_logs_created_at ON audit_logs (created_at);

CREATE INDEX ix_audit_logs_actor_id ON audit_logs (actor_id);

CREATE INDEX ix_audit_logs_action ON audit_logs (action);

CREATE TABLE auth_sessions (
	user_id VARCHAR(36) NOT NULL, 
	token_hash VARCHAR(64) NOT NULL, 
	csrf_hash VARCHAR(64) NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	UNIQUE (token_hash)
);

CREATE INDEX ix_auth_sessions_user_id ON auth_sessions (user_id);

CREATE INDEX ix_auth_sessions_created_at ON auth_sessions (created_at);

CREATE INDEX ix_auth_sessions_expires_at ON auth_sessions (expires_at);

CREATE TABLE courses (
	code VARCHAR(30) NOT NULL, 
	name VARCHAR(150) NOT NULL, 
	description TEXT NOT NULL, 
	credits INTEGER NOT NULL, 
	department_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (credits BETWEEN 1 AND 30), 
	UNIQUE (code), 
	FOREIGN KEY(department_id) REFERENCES departments (id)
);

CREATE INDEX ix_courses_created_at ON courses (created_at);

CREATE INDEX ix_courses_department_id ON courses (department_id);

CREATE INDEX ix_courses_name ON courses (name);

CREATE TABLE notifications (
	user_id VARCHAR(36) NOT NULL, 
	title VARCHAR(150) NOT NULL, 
	message TEXT NOT NULL, 
	read BOOLEAN NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_notifications_user_id ON notifications (user_id);

CREATE INDEX ix_notifications_created_at ON notifications (created_at);

CREATE TABLE password_resets (
	user_id VARCHAR(36) NOT NULL, 
	token_hash VARCHAR(64) NOT NULL, 
	expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	used BOOLEAN NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	UNIQUE (token_hash)
);

CREATE INDEX ix_password_resets_user_id ON password_resets (user_id);

CREATE INDEX ix_password_resets_created_at ON password_resets (created_at);

CREATE TABLE students (
	user_id VARCHAR(36) NOT NULL, 
	student_number VARCHAR(40) NOT NULL, 
	department_id VARCHAR(36), 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	UNIQUE (student_number), 
	FOREIGN KEY(department_id) REFERENCES departments (id)
);

CREATE INDEX ix_students_created_at ON students (created_at);

CREATE TABLE surveys (
	title VARCHAR(150) NOT NULL, 
	description TEXT NOT NULL, 
	active BOOLEAN NOT NULL, 
	created_by VARCHAR(36) NOT NULL, 
	closes_on DATE, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(created_by) REFERENCES users (id)
);

CREATE INDEX ix_surveys_created_at ON surveys (created_at);

CREATE TABLE teachers (
	user_id VARCHAR(36) NOT NULL, 
	department_id VARCHAR(36), 
	title VARCHAR(100) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (user_id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(department_id) REFERENCES departments (id)
);

CREATE INDEX ix_teachers_created_at ON teachers (created_at);

CREATE TABLE course_offerings (
	course_id VARCHAR(36) NOT NULL, 
	teacher_id VARCHAR(36) NOT NULL, 
	semester_id VARCHAR(36) NOT NULL, 
	capacity INTEGER NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (course_id, semester_id), 
	CHECK (capacity > 0), 
	FOREIGN KEY(course_id) REFERENCES courses (id), 
	FOREIGN KEY(teacher_id) REFERENCES users (id), 
	FOREIGN KEY(semester_id) REFERENCES semesters (id)
);

CREATE INDEX ix_course_offerings_created_at ON course_offerings (created_at);

CREATE INDEX ix_course_offerings_teacher_id ON course_offerings (teacher_id);

CREATE INDEX ix_course_offerings_semester_id ON course_offerings (semester_id);

CREATE INDEX ix_course_offerings_course_id ON course_offerings (course_id);

CREATE TABLE survey_questions (
	survey_id VARCHAR(36) NOT NULL, 
	prompt VARCHAR(500) NOT NULL, 
	kind VARCHAR(20) NOT NULL, 
	required BOOLEAN NOT NULL, 
	options JSON NOT NULL, 
	position INTEGER NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (kind IN ('text','rating','choice')), 
	UNIQUE (survey_id, position), 
	FOREIGN KEY(survey_id) REFERENCES surveys (id) ON DELETE CASCADE
);

CREATE INDEX ix_survey_questions_created_at ON survey_questions (created_at);

CREATE INDEX ix_survey_questions_survey_id ON survey_questions (survey_id);

CREATE TABLE survey_responses (
	survey_id VARCHAR(36) NOT NULL, 
	student_id VARCHAR(36) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (survey_id, student_id), 
	FOREIGN KEY(survey_id) REFERENCES surveys (id) ON DELETE CASCADE, 
	FOREIGN KEY(student_id) REFERENCES users (id)
);

CREATE INDEX ix_survey_responses_survey_id ON survey_responses (survey_id);

CREATE INDEX ix_survey_responses_student_id ON survey_responses (student_id);

CREATE INDEX ix_survey_responses_created_at ON survey_responses (created_at);

CREATE TABLE ai_summaries (
	offering_id VARCHAR(36) NOT NULL, 
	requested_by VARCHAR(36) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	summary TEXT NOT NULL, 
	strengths JSON NOT NULL, 
	concerns JSON NOT NULL, 
	source_feedback_ids JSON NOT NULL, 
	source_count INTEGER NOT NULL, 
	model VARCHAR(100) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(offering_id) REFERENCES course_offerings (id), 
	FOREIGN KEY(requested_by) REFERENCES users (id)
);

CREATE INDEX ix_ai_summaries_offering_id ON ai_summaries (offering_id);

CREATE INDEX ix_ai_summaries_created_at ON ai_summaries (created_at);

CREATE TABLE enrollments (
	student_id VARCHAR(36) NOT NULL, 
	offering_id VARCHAR(36) NOT NULL, 
	active BOOLEAN NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (student_id, offering_id), 
	FOREIGN KEY(student_id) REFERENCES users (id), 
	FOREIGN KEY(offering_id) REFERENCES course_offerings (id)
);

CREATE INDEX ix_enrollments_created_at ON enrollments (created_at);

CREATE INDEX ix_enrollments_offering_id ON enrollments (offering_id);

CREATE INDEX ix_enrollments_student_id ON enrollments (student_id);

CREATE TABLE survey_answers (
	response_id VARCHAR(36) NOT NULL, 
	question_id VARCHAR(36) NOT NULL, 
	value JSON NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (response_id, question_id), 
	FOREIGN KEY(response_id) REFERENCES survey_responses (id) ON DELETE CASCADE, 
	FOREIGN KEY(question_id) REFERENCES survey_questions (id) ON DELETE CASCADE
);

CREATE INDEX ix_survey_answers_created_at ON survey_answers (created_at);

CREATE INDEX ix_survey_answers_response_id ON survey_answers (response_id);

CREATE TABLE ai_recommendations (
	summary_id VARCHAR(36) NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	action TEXT NOT NULL, 
	evidence_ids JSON NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(summary_id) REFERENCES ai_summaries (id) ON DELETE CASCADE
);

CREATE INDEX ix_ai_recommendations_summary_id ON ai_recommendations (summary_id);

CREATE INDEX ix_ai_recommendations_created_at ON ai_recommendations (created_at);

CREATE TABLE feedback (
	enrollment_id VARCHAR(36) NOT NULL, 
	body TEXT NOT NULL, 
	anonymous BOOLEAN NOT NULL, 
	moderation_status VARCHAR(20) NOT NULL, 
	moderation_reason VARCHAR(500) NOT NULL, 
	ai_status VARCHAR(20) NOT NULL, 
	version INTEGER NOT NULL, 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	is_seed BOOLEAN NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (moderation_status IN ('approved','hidden','pending')), 
	CHECK (length(body) BETWEEN 10 AND 5000), 
	UNIQUE (enrollment_id), 
	FOREIGN KEY(enrollment_id) REFERENCES enrollments (id)
);

CREATE INDEX ix_feedback_created_at ON feedback (created_at);

CREATE INDEX ix_feedback_moderation_status ON feedback (moderation_status);

CREATE INDEX ix_feedback_ai_status ON feedback (ai_status);

CREATE INDEX ix_feedback_moderation_created ON feedback (moderation_status, created_at);

CREATE TABLE ai_jobs (
	feedback_id VARCHAR(36), 
	summary_id VARCHAR(36), 
	source_version INTEGER NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	attempts INTEGER NOT NULL, 
	available_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	locked_at TIMESTAMP WITH TIME ZONE, 
	error_code VARCHAR(100) NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CHECK ((feedback_id IS NOT NULL) <> (summary_id IS NOT NULL)), 
	UNIQUE (feedback_id), 
	FOREIGN KEY(feedback_id) REFERENCES feedback (id) ON DELETE CASCADE, 
	UNIQUE (summary_id), 
	FOREIGN KEY(summary_id) REFERENCES ai_summaries (id) ON DELETE CASCADE
);

CREATE INDEX ix_ai_jobs_status ON ai_jobs (status);

CREATE INDEX ix_ai_jobs_created_at ON ai_jobs (created_at);

CREATE INDEX ix_ai_jobs_available_at ON ai_jobs (available_at);

CREATE INDEX ix_ai_job_poll ON ai_jobs (status, available_at);

CREATE TABLE feedback_ratings (
	feedback_id VARCHAR(36) NOT NULL, 
	category_id VARCHAR(36) NOT NULL, 
	score INTEGER NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (feedback_id, category_id), 
	CHECK (score BETWEEN 1 AND 5), 
	FOREIGN KEY(feedback_id) REFERENCES feedback (id) ON DELETE CASCADE, 
	FOREIGN KEY(category_id) REFERENCES feedback_categories (id)
);

CREATE INDEX ix_feedback_ratings_created_at ON feedback_ratings (created_at);

CREATE INDEX ix_feedback_ratings_feedback_id ON feedback_ratings (feedback_id);

CREATE TABLE sentiment_analysis (
	feedback_id VARCHAR(36) NOT NULL, 
	sentiment VARCHAR(20) NOT NULL, 
	confidence FLOAT, 
	topics JSON NOT NULL, 
	language VARCHAR(20) NOT NULL, 
	model VARCHAR(100) NOT NULL, 
	source_version INTEGER NOT NULL, 
	id VARCHAR(36) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (sentiment IN ('positive','neutral','negative')), 
	CHECK (confidence IS NULL OR (confidence >= 0 AND confidence <= 1)), 
	UNIQUE (feedback_id), 
	FOREIGN KEY(feedback_id) REFERENCES feedback (id) ON DELETE CASCADE
);

CREATE INDEX ix_sentiment_analysis_sentiment ON sentiment_analysis (sentiment);

CREATE INDEX ix_sentiment_analysis_created_at ON sentiment_analysis (created_at);
