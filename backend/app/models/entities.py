from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import String, Text, Integer, Float, Boolean, Date, DateTime, ForeignKey, UniqueConstraint, CheckConstraint, JSON, Index
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def now():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Entity:
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class Role(Entity, Base):
    __tablename__ = "roles"
    name: Mapped[str] = mapped_column(String(20), unique=True)
    __table_args__ = (CheckConstraint("name IN ('student','teacher','admin')"),)


class User(Entity, Base):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(Text)
    role_id: Mapped[str] = mapped_column(ForeignKey("roles.id"), index=True)
    role: Mapped[Role] = relationship(lazy="joined")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    bio: Mapped[str] = mapped_column(Text, default="")
    language: Mapped[str] = mapped_column(String(5), default="en")
    theme: Mapped[str] = mapped_column(String(10), default="light")
    is_seed: Mapped[bool] = mapped_column(Boolean, default=False)
    __table_args__ = (CheckConstraint("theme IN ('light','dark','system')"), CheckConstraint("language IN ('en','ru','kk')"))


class Faculty(Entity, Base):
    __tablename__ = "faculties"
    name: Mapped[str] = mapped_column(String(150), unique=True)


class Department(Entity, Base):
    __tablename__ = "departments"
    name: Mapped[str] = mapped_column(String(150), unique=True)
    faculty_id: Mapped[str] = mapped_column(ForeignKey("faculties.id"), index=True)


class Student(Entity, Base):
    __tablename__ = "students"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    student_number: Mapped[str] = mapped_column(String(40), unique=True)
    department_id: Mapped[str | None] = mapped_column(ForeignKey("departments.id"), nullable=True)


class Teacher(Entity, Base):
    __tablename__ = "teachers"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    department_id: Mapped[str | None] = mapped_column(ForeignKey("departments.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(100), default="Lecturer")


class Semester(Entity, Base):
    __tablename__ = "semesters"
    name: Mapped[str] = mapped_column(String(100), unique=True)
    starts_on: Mapped[datetime] = mapped_column(Date)
    ends_on: Mapped[datetime] = mapped_column(Date)
    enrollment_open: Mapped[bool] = mapped_column(Boolean, default=True)
    feedback_open: Mapped[bool] = mapped_column(Boolean, default=True)
    __table_args__ = (CheckConstraint("ends_on >= starts_on"),)


class Course(Entity, Base):
    __tablename__ = "courses"
    code: Mapped[str] = mapped_column(String(30), unique=True)
    name: Mapped[str] = mapped_column(String(150), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    credits: Mapped[int] = mapped_column(Integer, default=3)
    department_id: Mapped[str] = mapped_column(ForeignKey("departments.id"), index=True)
    __table_args__ = (CheckConstraint("credits BETWEEN 1 AND 30"),)


class Offering(Entity, Base):
    __tablename__ = "course_offerings"
    course_id: Mapped[str] = mapped_column(ForeignKey("courses.id"), index=True)
    teacher_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    semester_id: Mapped[str] = mapped_column(ForeignKey("semesters.id"), index=True)
    capacity: Mapped[int] = mapped_column(Integer, default=100)
    __table_args__ = (UniqueConstraint("course_id", "semester_id"), CheckConstraint("capacity > 0"))


class Enrollment(Entity, Base):
    __tablename__ = "enrollments"
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    offering_id: Mapped[str] = mapped_column(ForeignKey("course_offerings.id"), index=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    __table_args__ = (UniqueConstraint("student_id", "offering_id"),)


class Feedback(Entity, Base):
    __tablename__ = "feedback"
    enrollment_id: Mapped[str] = mapped_column(ForeignKey("enrollments.id"), unique=True)
    body: Mapped[str] = mapped_column(Text)
    anonymous: Mapped[bool] = mapped_column(Boolean, default=True)
    moderation_status: Mapped[str] = mapped_column(String(20), default="approved", index=True)
    moderation_reason: Mapped[str] = mapped_column(String(500), default="")
    ai_status: Mapped[str] = mapped_column(String(20), default="unconfigured", index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    is_seed: Mapped[bool] = mapped_column(Boolean, default=False)
    __table_args__ = (CheckConstraint("moderation_status IN ('approved','hidden','pending')"), CheckConstraint("length(body) BETWEEN 10 AND 5000"))


class FeedbackCategory(Entity, Base):
    __tablename__ = "feedback_categories"
    name: Mapped[str] = mapped_column(String(100), unique=True)
    description: Mapped[str] = mapped_column(Text, default="")


class FeedbackRating(Entity, Base):
    __tablename__ = "feedback_ratings"
    feedback_id: Mapped[str] = mapped_column(ForeignKey("feedback.id", ondelete="CASCADE"), index=True)
    category_id: Mapped[str] = mapped_column(ForeignKey("feedback_categories.id"))
    score: Mapped[int] = mapped_column(Integer)
    __table_args__ = (UniqueConstraint("feedback_id", "category_id"), CheckConstraint("score BETWEEN 1 AND 5"))


class SentimentAnalysis(Entity, Base):
    __tablename__ = "sentiment_analysis"
    feedback_id: Mapped[str] = mapped_column(ForeignKey("feedback.id", ondelete="CASCADE"), unique=True)
    sentiment: Mapped[str] = mapped_column(String(20), index=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    topics: Mapped[list] = mapped_column(JSON)
    language: Mapped[str] = mapped_column(String(20))
    model: Mapped[str] = mapped_column(String(100))
    source_version: Mapped[int] = mapped_column(Integer)
    __table_args__ = (CheckConstraint("sentiment IN ('positive','neutral','negative')"), CheckConstraint("confidence IS NULL OR (confidence >= 0 AND confidence <= 1)"))


class AISummary(Entity, Base):
    __tablename__ = "ai_summaries"
    offering_id: Mapped[str] = mapped_column(ForeignKey("course_offerings.id"), index=True)
    requested_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    summary: Mapped[str] = mapped_column(Text, default="")
    strengths: Mapped[list] = mapped_column(JSON, default=list)
    concerns: Mapped[list] = mapped_column(JSON, default=list)
    source_feedback_ids: Mapped[list] = mapped_column(JSON)
    source_count: Mapped[int] = mapped_column(Integer)
    model: Mapped[str] = mapped_column(String(100))


class AIRecommendation(Entity, Base):
    __tablename__ = "ai_recommendations"
    summary_id: Mapped[str] = mapped_column(ForeignKey("ai_summaries.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    action: Mapped[str] = mapped_column(Text)
    evidence_ids: Mapped[list] = mapped_column(JSON)


class AIJob(Entity, Base):
    __tablename__ = "ai_jobs"
    feedback_id: Mapped[str | None] = mapped_column(ForeignKey("feedback.id", ondelete="CASCADE"), unique=True, nullable=True)
    summary_id: Mapped[str | None] = mapped_column(ForeignKey("ai_summaries.id", ondelete="CASCADE"), unique=True, nullable=True)
    source_version: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    available_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_code: Mapped[str] = mapped_column(String(100), default="")
    __table_args__ = (CheckConstraint("(feedback_id IS NOT NULL) <> (summary_id IS NOT NULL)"),)


class Survey(Entity, Base):
    __tablename__ = "surveys"
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text, default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    closes_on: Mapped[datetime | None] = mapped_column(Date, nullable=True)


class SurveyQuestion(Entity, Base):
    __tablename__ = "survey_questions"
    survey_id: Mapped[str] = mapped_column(ForeignKey("surveys.id", ondelete="CASCADE"), index=True)
    prompt: Mapped[str] = mapped_column(String(500))
    kind: Mapped[str] = mapped_column(String(20))
    required: Mapped[bool] = mapped_column(Boolean, default=True)
    options: Mapped[list] = mapped_column(JSON, default=list)
    position: Mapped[int] = mapped_column(Integer)
    __table_args__ = (CheckConstraint("kind IN ('text','rating','choice')"), UniqueConstraint("survey_id", "position"))


class SurveyResponse(Entity, Base):
    __tablename__ = "survey_responses"
    survey_id: Mapped[str] = mapped_column(ForeignKey("surveys.id", ondelete="CASCADE"), index=True)
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    __table_args__ = (UniqueConstraint("survey_id", "student_id"),)


class SurveyAnswer(Entity, Base):
    __tablename__ = "survey_answers"
    response_id: Mapped[str] = mapped_column(ForeignKey("survey_responses.id", ondelete="CASCADE"), index=True)
    question_id: Mapped[str] = mapped_column(ForeignKey("survey_questions.id", ondelete="CASCADE"))
    value: Mapped[dict] = mapped_column(JSON)
    __table_args__ = (UniqueConstraint("response_id", "question_id"),)


class Notification(Entity, Base):
    __tablename__ = "notifications"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(150))
    message: Mapped[str] = mapped_column(Text)
    read: Mapped[bool] = mapped_column(Boolean, default=False)


class AuditLog(Entity, Base):
    __tablename__ = "audit_logs"
    actor_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(100), index=True)
    entity: Mapped[str] = mapped_column(String(50))
    entity_id: Mapped[str] = mapped_column(String(100))


class AuthSession(Entity, Base):
    __tablename__ = "auth_sessions"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    csrf_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class PasswordReset(Entity, Base):
    __tablename__ = "password_resets"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used: Mapped[bool] = mapped_column(Boolean, default=False)


class AuthAttempt(Entity, Base):
    __tablename__ = "auth_attempts"
    key: Mapped[str] = mapped_column(String(64), index=True)


class SystemSetting(Base):
    __tablename__ = "system_settings"
    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON)


Index("ix_feedback_moderation_created", Feedback.moderation_status, Feedback.created_at)
Index("ix_ai_job_poll", AIJob.status, AIJob.available_at)
