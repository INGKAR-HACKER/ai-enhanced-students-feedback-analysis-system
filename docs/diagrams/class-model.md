# UML class model

```mermaid
classDiagram
  User --> Role : assigned
  User --> Student : profile
  User --> Teacher : profile
  Faculty "1" --> "many" Department
  Department "1" --> "many" Course
  Course "1" --> "many" Offering
  Semester "1" --> "many" Offering
  User "1" --> "many" Offering : teaches
  User "1" --> "many" Enrollment : enrolls
  Offering "1" --> "many" Enrollment
  Enrollment "1" --> "0..1" Feedback
  Feedback "1" --> "5" FeedbackRating
  FeedbackRating --> FeedbackCategory
  Feedback "1" --> "0..1" SentimentAnalysis
  Offering "1" --> "many" AISummary
  AISummary "1" --> "many" AIRecommendation
  Survey "1" --> "many" SurveyQuestion
  Survey "1" --> "many" SurveyResponse
  SurveyResponse "1" --> "many" SurveyAnswer
  User "1" --> "many" AuthSession
```

Column-level types and foreign keys are documented in the ER model and frozen PostgreSQL schema. Source classes live in backend/app/models/entities.py.
