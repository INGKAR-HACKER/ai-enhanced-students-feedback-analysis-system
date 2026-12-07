# Relational model

```mermaid
erDiagram
  auth_attempts {
    VARCHAR key
    VARCHAR id PK
    DATETIME created_at
  }
  faculties {
    VARCHAR name
    VARCHAR id PK
    DATETIME created_at
  }
  feedback_categories {
    VARCHAR name
    TEXT description
    VARCHAR id PK
    DATETIME created_at
  }
  roles {
    VARCHAR name
    VARCHAR id PK
    DATETIME created_at
  }
  semesters {
    VARCHAR name
    DATE starts_on
    DATE ends_on
    BOOLEAN enrollment_open
    BOOLEAN feedback_open
    VARCHAR id PK
    DATETIME created_at
  }
  system_settings {
    VARCHAR key PK
    JSON value
  }
  departments {
    VARCHAR name
    VARCHAR faculty_id FK
    VARCHAR id PK
    DATETIME created_at
  }
  faculties ||--o{ departments : references
  users {
    VARCHAR email
    VARCHAR name
    TEXT password_hash
    VARCHAR role_id FK
    BOOLEAN active
    TEXT bio
    VARCHAR language
    VARCHAR theme
    BOOLEAN is_seed
    VARCHAR id PK
    DATETIME created_at
  }
  roles ||--o{ users : references
  audit_logs {
    VARCHAR actor_id FK
    VARCHAR action
    VARCHAR entity
    VARCHAR entity_id
    VARCHAR id PK
    DATETIME created_at
  }
  users ||--o{ audit_logs : references
  auth_sessions {
    VARCHAR user_id FK
    VARCHAR token_hash
    VARCHAR csrf_hash
    DATETIME expires_at
    VARCHAR id PK
    DATETIME created_at
  }
  users ||--o{ auth_sessions : references
  courses {
    VARCHAR code
    VARCHAR name
    TEXT description
    INTEGER credits
    VARCHAR department_id FK
    VARCHAR id PK
    DATETIME created_at
  }
  departments ||--o{ courses : references
  notifications {
    VARCHAR user_id FK
    VARCHAR title
    TEXT message
    BOOLEAN read
    VARCHAR id PK
    DATETIME created_at
  }
  users ||--o{ notifications : references
  password_resets {
    VARCHAR user_id FK
    VARCHAR token_hash
    DATETIME expires_at
    BOOLEAN used
    VARCHAR id PK
    DATETIME created_at
  }
  users ||--o{ password_resets : references
  students {
    VARCHAR user_id FK
    VARCHAR student_number
    VARCHAR department_id FK
    VARCHAR id PK
    DATETIME created_at
  }
  users ||--o{ students : references
  departments ||--o{ students : references
  surveys {
    VARCHAR title
    TEXT description
    BOOLEAN active
    VARCHAR created_by FK
    DATE closes_on
    VARCHAR id PK
    DATETIME created_at
  }
  users ||--o{ surveys : references
  teachers {
    VARCHAR user_id FK
    VARCHAR department_id FK
    VARCHAR title
    VARCHAR id PK
    DATETIME created_at
  }
  users ||--o{ teachers : references
  departments ||--o{ teachers : references
  course_offerings {
    VARCHAR course_id FK
    VARCHAR teacher_id FK
    VARCHAR semester_id FK
    INTEGER capacity
    VARCHAR id PK
    DATETIME created_at
  }
  users ||--o{ course_offerings : references
  semesters ||--o{ course_offerings : references
  courses ||--o{ course_offerings : references
  survey_questions {
    VARCHAR survey_id FK
    VARCHAR prompt
    VARCHAR kind
    BOOLEAN required
    JSON options
    INTEGER position
    VARCHAR id PK
    DATETIME created_at
  }
  surveys ||--o{ survey_questions : references
  survey_responses {
    VARCHAR survey_id FK
    VARCHAR student_id FK
    VARCHAR id PK
    DATETIME created_at
  }
  surveys ||--o{ survey_responses : references
  users ||--o{ survey_responses : references
  ai_summaries {
    VARCHAR offering_id FK
    VARCHAR requested_by FK
    VARCHAR status
    TEXT summary
    JSON strengths
    JSON concerns
    JSON source_feedback_ids
    INTEGER source_count
    VARCHAR model
    VARCHAR id PK
    DATETIME created_at
  }
  course_offerings ||--o{ ai_summaries : references
  users ||--o{ ai_summaries : references
  enrollments {
    VARCHAR student_id FK
    VARCHAR offering_id FK
    BOOLEAN active
    VARCHAR id PK
    DATETIME created_at
  }
  users ||--o{ enrollments : references
  course_offerings ||--o{ enrollments : references
  survey_answers {
    VARCHAR response_id FK
    VARCHAR question_id FK
    JSON value
    VARCHAR id PK
    DATETIME created_at
  }
  survey_responses ||--o{ survey_answers : references
  survey_questions ||--o{ survey_answers : references
  ai_recommendations {
    VARCHAR summary_id FK
    VARCHAR title
    TEXT action
    JSON evidence_ids
    VARCHAR id PK
    DATETIME created_at
  }
  ai_summaries ||--o{ ai_recommendations : references
  feedback {
    VARCHAR enrollment_id FK
    TEXT body
    BOOLEAN anonymous
    VARCHAR moderation_status
    VARCHAR moderation_reason
    VARCHAR ai_status
    INTEGER version
    DATETIME updated_at
    BOOLEAN is_seed
    VARCHAR id PK
    DATETIME created_at
  }
  enrollments ||--o{ feedback : references
  ai_jobs {
    VARCHAR feedback_id FK
    VARCHAR summary_id FK
    INTEGER source_version
    VARCHAR status
    INTEGER attempts
    DATETIME available_at
    DATETIME locked_at
    VARCHAR error_code
    VARCHAR id PK
    DATETIME created_at
  }
  feedback ||--o{ ai_jobs : references
  ai_summaries ||--o{ ai_jobs : references
  feedback_ratings {
    VARCHAR feedback_id FK
    VARCHAR category_id FK
    INTEGER score
    VARCHAR id PK
    DATETIME created_at
  }
  feedback_categories ||--o{ feedback_ratings : references
  feedback ||--o{ feedback_ratings : references
  sentiment_analysis {
    VARCHAR feedback_id FK
    VARCHAR sentiment
    FLOAT confidence
    JSON topics
    VARCHAR language
    VARCHAR model
    INTEGER source_version
    VARCHAR id PK
    DATETIME created_at
  }
  feedback ||--o{ sentiment_analysis : references
```

All application identifiers are UUID strings; dates and timestamps are separate SQL types. Teacher assignment belongs to a course offering so historical semesters retain their assigned teacher. Anonymous feedback retains an internal owner reference for student history and duplicate prevention; staff serializers omit it. Session and reset tokens are stored as SHA-256 hashes.