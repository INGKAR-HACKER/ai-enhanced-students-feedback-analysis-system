"""Explicit synthetic demonstration data; never runs automatically or in production."""
import os
from datetime import date, timedelta
from sqlalchemy import select, func
from app.core.config import get_settings
from app.database.session import SessionLocal
from app.database.bootstrap import bootstrap
from app.core.security import hash_password
from app.models.entities import User, Role, Student, Teacher, Faculty, Department, Semester, Course, Offering, Enrollment, Feedback, FeedbackRating, FeedbackCategory, Notification, Survey, SurveyQuestion, now

DEPARTMENTS = ["Computer Science", "Business & Economics", "Engineering", "Natural Sciences", "Arts & Humanities"]
COURSES = ["Data Structures", "Database Systems", "Software Engineering", "Machine Learning", "Web Development", "Cybersecurity",
           "Microeconomics", "Financial Accounting", "Business Strategy", "Marketing Principles", "Statistics for Business", "Entrepreneurship",
           "Engineering Mathematics", "Circuit Analysis", "Thermodynamics", "Design Thinking", "Control Systems", "Materials Science",
           "Applied Physics", "Organic Chemistry", "Environmental Science", "Molecular Biology", "Probability Theory", "Linear Algebra",
           "Academic Writing", "Modern History", "Ethics & Society", "Visual Communication", "Research Methods", "Introduction to Philosophy"]
COMMENTS = [
    ("The weekly practical sessions make complex ideas clear. The teacher gives useful feedback and the course materials are well organized.", 5),
    ("The content is relevant, but assessment deadlines overlap. Please publish a single calendar and clearer grading criteria.", 3),
    ("The workload is difficult to manage and feedback arrives too late to improve the next assignment. More worked examples would help.", 2),
    ("Преподаватель понятно объясняет материал и отвечает на вопросы. Практические задания помогают закрепить знания.", 5),
    ("Материалы полезные, но критерии оценивания нужно объяснять заранее. Хотелось бы больше времени на обсуждение заданий.", 3),
    ("Сабақтар түсінікті және практикалық тапсырмалар пайдалы. Оқытушы сұрақтарға толық жауап береді.", 5),
    ("Тапсырмалар тым көп, бағалау талаптары түсініксіз. Кері байланысты уақытында беруді сұраймын.", 2),
]


def main():
    if get_settings().app_env == "production":
        raise SystemExit("Demonstration seed is forbidden in production")
    password = os.environ.get("DEMO_PASSWORD", "")
    if len(password) < 12:
        raise SystemExit("Set DEMO_PASSWORD to a unique password of at least 12 characters")
    with SessionLocal() as db:
        if db.scalar(select(func.count()).select_from(User)):
            raise SystemExit("Seed requires an empty users table; no records were changed")
        bootstrap(db)
        roles = {r.name: r.id for r in db.scalars(select(Role)).all()}
        hashed = hash_password(password)
        faculty = Faculty(name="Demonstration University")
        db.add(faculty)
        db.flush()
        departments = [Department(name=name, faculty_id=faculty.id) for name in DEPARTMENTS]
        db.add_all(departments)
        db.flush()
        admin = User(name="Alex Morgan", email="admin@example.edu", password_hash=hashed, role_id=roles["admin"], is_seed=True)
        teachers = [User(name=f"{['Dr. Maya Chen','Dr. Daniel Brooks','Dr. Aisha Karim','Prof. Elena Petrova','Dr. Arman Sadykov'][i % 5]} {i // 5 + 1}", email="teacher@example.edu" if i == 0 else f"teacher{i+1}@example.edu", password_hash=hashed, role_id=roles["teacher"], is_seed=True) for i in range(20)]
        students = [User(name=f"{['Amelia','Noah','Amina','Daniel','Sofia','Arman','Mila','Ali','Daria','Timur'][i%10]} {['Taylor','Kim','Sadykova','Wilson','Patel','Zhang','Morgan','Karim','Petrova','Lee'][i//10]}", email="student@example.edu" if i == 0 else f"student{i+1}@example.edu", password_hash=hashed, role_id=roles["student"], is_seed=True) for i in range(100)]
        db.add_all([admin, *teachers, *students])
        db.flush()
        db.add_all([Teacher(user_id=u.id, department_id=departments[i%5].id, title="Senior Lecturer") for i, u in enumerate(teachers)])
        db.add_all([Student(user_id=u.id, student_number=f"DEMO-{2026000+i}", department_id=departments[i%5].id) for i, u in enumerate(students)])
        semesters = [Semester(name="Fall 2025", starts_on=date(2025,9,1), ends_on=date(2025,12,31), enrollment_open=False, feedback_open=False), Semester(name="Spring 2026", starts_on=date(2026,1,15), ends_on=date(2026,5,31), enrollment_open=False, feedback_open=False), Semester(name="Fall 2026", starts_on=date(2026,9,1), ends_on=date(2026,12,31))]
        courses = [Course(code=f"{['CS','BUS','ENG','SCI','HUM'][i//6]}{101+i%6}", name=name, description=f"Explore core concepts, applied methods, and collaborative work in {name.lower()}.", credits=3+i%3, department_id=departments[i//6].id) for i,name in enumerate(COURSES)]
        db.add_all([*semesters,*courses])
        db.flush()
        offerings = [Offering(course_id=c.id, semester_id=s.id, teacher_id=teachers[i%20].id, capacity=120) for s in semesters for i,c in enumerate(courses)]
        db.add_all(offerings)
        db.flush()
        categories = db.scalars(select(FeedbackCategory).order_by(FeedbackCategory.name)).all()
        count = 0
        for i, student in enumerate(students):
            for j in range(15):
                # Distribute records across all courses, teachers and semesters deterministically.
                offering = offerings[(i*7+j*11)%len(offerings)]
                enrollment = Enrollment(student_id=student.id, offering_id=offering.id)
                db.add(enrollment)
                db.flush()
                if j < 6:
                    text, score = COMMENTS[(i+j)%len(COMMENTS)]
                    feedback = Feedback(enrollment_id=enrollment.id, body=text, anonymous=(i+j)%4 != 0, ai_status="unconfigured", is_seed=True, created_at=now()-timedelta(days=(i*3+j)%160), updated_at=now()-timedelta(days=(i*3+j)%160))
                    db.add(feedback)
                    db.flush()
                    db.add_all([FeedbackRating(feedback_id=feedback.id, category_id=c.id, score=max(1,min(5,score+(k%3-1)))) for k,c in enumerate(categories)])
                    count += 1
            db.add(Notification(user_id=student.id, title="Demonstration workspace", message="These courses and comments are synthetic seed records for evaluation. AI results are not fabricated."))
        survey = Survey(title="Campus learning experience", description="Help us improve learning spaces, support services and student experience.", created_by=admin.id, closes_on=date(2027,1,31))
        db.add(survey)
        db.flush()
        db.add_all([SurveyQuestion(survey_id=survey.id, prompt="How satisfied are you with learning spaces?", kind="rating", position=0), SurveyQuestion(survey_id=survey.id, prompt="Which support should we prioritize?", kind="choice", options=["Academic advising","Digital resources","Wellbeing services"], position=1), SurveyQuestion(survey_id=survey.id, prompt="What would improve your learning experience?", kind="text", required=False, position=2)])
        db.commit()
        print(f"Synthetic seed committed: 100 students, 20 teachers, 30 courses, 5 departments, 3 semesters, {count} feedback records. No AI results were invented.")


if __name__ == "__main__":
    main()
