# Architecture and interaction design

```mermaid
flowchart LR
  Browser[React / TypeScript / Vite] --> Proxy[Same-origin API proxy]
  Proxy --> API[FastAPI + authorization]
  API --> DB[(PostgreSQL)]
  Worker[Durable AI polling worker] --> DB
  Worker --> Provider[OpenAI structured output]
  API --> SMTP[SMTP password reset delivery]
```

```mermaid
sequenceDiagram
  actor Student
  participant UI as React
  participant API as FastAPI
  participant DB as PostgreSQL
  participant Worker
  participant AI as AI provider
  Student->>UI: Submit enrolled course feedback
  UI->>API: POST feedback + session + CSRF
  API->>DB: Check enrollment; insert feedback and ratings
  DB-->>API: Commit
  API-->>UI: Saved; pending/unconfigured status
  Worker->>DB: Claim pending row (skip locked)
  Worker->>AI: Redacted comment, strict schema
  AI-->>Worker: Sentiment, topics, language
  Worker->>DB: Validate and persist result
```

```mermaid
flowchart TB
  Student --> Register[Register / sign in]
  Student --> Enroll[Enroll in course]
  Student --> Evaluate[Submit / edit own feedback]
  Student --> Survey[Answer survey]
  Teacher --> Assigned[Review assigned course feedback]
  Teacher --> Analysis[Request AI synthesis and reports]
  Administrator --> Academic[Manage users and academic structure]
  Administrator --> Moderate[Moderate and audit]
  Administrator --> Analysis
```

## Interface wireframes

Desktop: fixed navy navigation rail, contextual page heading, semester/course filters, four key metrics, broad trend panel beside sentiment distribution, full-width actionable table. Student: enrolled courses and feedback completion; teacher: assigned course evidence and synthesis; administrator: institution totals and moderation queue. Mobile: collapsible navigation and vertically stacked charts; tables scroll inside their regions. No fabricated statistics appear in the UI.
