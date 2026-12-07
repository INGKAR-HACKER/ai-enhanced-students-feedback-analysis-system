from datetime import date
import pytest
from sqlalchemy import select
from app.models.entities import User, Role, Faculty, Department, Semester, Course, Offering, Feedback, FeedbackCategory, Enrollment
from app.core.security import hash_password
from conftest import csrf

PASSWORD = "WorkflowPassword!2026"


@pytest.fixture
def university(db):
    roles={r.name:r.id for r in db.scalars(select(Role)).all()}
    hashed=hash_password(PASSWORD)
    people={name:User(name=name.title(),email=f"{name}@example.edu",password_hash=hashed,role_id=roles[role]) for name,role in [("student","student"),("otherstudent","student"),("teacher","teacher"),("otherteacher","teacher"),("admin","admin")]}
    db.add_all(list(people.values()))
    faculty=Faculty(name="Computing");db.add(faculty);db.flush()
    department=Department(name="Computer Science",faculty_id=faculty.id);db.add(department);db.flush()
    semester=Semester(name="Test semester",starts_on=date(2026,1,1),ends_on=date(2027,12,31));db.add(semester)
    course=Course(name="Database Systems",code="CS101",department_id=department.id);other=Course(name="Networks",code="CS102",department_id=department.id)
    db.add_all([course,other]);db.flush()
    offerings=[Offering(course_id=c.id,teacher_id=people[t].id,semester_id=semester.id,capacity=1) for c,t in [(course,"teacher"),(other,"otherteacher")]]
    db.add_all(offerings);db.commit()
    return {"people":people,"offerings":offerings,"semester":semester,"department":department}


def login(client,name):
    client.cookies.clear()
    response=client.post("/api/auth/login",json={"email":f"{name}@example.edu","password":PASSWORD})
    assert response.status_code==200,response.text


def submit(client,db,offering):
    enrollment=client.post("/api/enrollments",headers=csrf(client),json={"offering_id":offering.id})
    assert enrollment.status_code==201,enrollment.text
    data={"enrollment_id":enrollment.json()["id"],"body":"The practical sessions are excellent, but assessment rubrics need clearer examples.","anonymous":True,"ratings":[{"category_id":c.id,"score":4} for c in db.scalars(select(FeedbackCategory)).all()]}
    response=client.post("/api/feedback",headers=csrf(client),json=data)
    assert response.status_code==201,response.text
    return response.json()["id"],data


def test_feedback_privacy_scope_and_durability(client,db,university):
    login(client,"student")
    identifier,data=submit(client,db,university["offerings"][0])
    enrollment_id=data["enrollment_id"]
    assert db.get(Feedback,identifier).body==data["body"]
    assert client.post("/api/feedback",headers=csrf(client),json=data).status_code==409
    assert client.get(f"/api/feedback/{identifier}").json()["can_edit"] is True
    data["body"]="Updated feedback: the tutorials are helpful and the explanations are very clear."
    assert client.put(f"/api/feedback/{identifier}",headers=csrf(client),json=data).status_code==200
    login(client,"teacher")
    result=client.get(f"/api/feedback/{identifier}")
    assert result.status_code==200
    assert result.json()["author"]=="Anonymous student"
    for secret in (enrollment_id,university["people"]["student"].id,"student@example.edu"):
        assert secret not in result.text
    assert "enrollment_id" not in result.json()
    assert client.get("/api/courses").json()["total"]==1
    login(client,"otherteacher")
    assert client.get(f"/api/feedback/{identifier}").status_code==404
    assert client.get(f"/api/feedback?offering_id={university['offerings'][0].id}").status_code==403
    assert client.post("/api/enrollments",headers=csrf(client),json={"offering_id":university["offerings"][0].id}).status_code==403


def test_enrollment_capacity_and_ownership(client,db,university):
    login(client,"student")
    identifier,data=submit(client,db,university["offerings"][0])
    login(client,"otherstudent")
    assert client.post("/api/enrollments",headers=csrf(client),json={"offering_id":university["offerings"][0].id}).status_code==409
    assert client.put(f"/api/feedback/{identifier}",headers=csrf(client),json=data).status_code==403
    assert client.delete(f"/api/feedback/{identifier}",headers=csrf(client)).status_code==403
    assert client.delete(f"/api/enrollments/{data['enrollment_id']}",headers=csrf(client)).status_code==403


def test_moderation_hides_feedback_from_teacher(client,db,university):
    login(client,"student");identifier,_=submit(client,db,university["offerings"][0])
    login(client,"admin")
    assert client.patch(f"/api/feedback/{identifier}/moderation",headers=csrf(client),json={"status":"hidden","reason":"Review requested by quality team"}).status_code==200
    login(client,"teacher")
    assert client.get("/api/feedback").json()["total"]==0
    login(client,"student")
    assert client.get(f"/api/feedback/{identifier}").json()["moderation_status"]=="hidden"


def test_survey_validation_single_response_and_results(client,db,university):
    login(client,"student")
    survey={"title":"Learning experience","questions":[{"prompt":"Overall experience?","kind":"rating"},{"prompt":"Preferred support?","kind":"choice","options":["Tutoring","Resources"]}]}
    assert client.post("/api/surveys",headers=csrf(client),json=survey).status_code==403
    login(client,"admin")
    created=client.post("/api/surveys",headers=csrf(client),json=survey)
    assert created.status_code==201,created.text
    identifier=created.json()["id"]
    qs=client.get(f"/api/surveys/{identifier}").json()["questions"]
    login(client,"student")
    assert client.post(f"/api/surveys/{identifier}/responses",headers=csrf(client),json={"answers":{qs[0]["id"]:6,qs[1]["id"]:"Tutoring"}}).status_code==422
    answers={"answers":{qs[0]["id"]:4,qs[1]["id"]:"Tutoring"}}
    assert client.post(f"/api/surveys/{identifier}/responses",headers=csrf(client),json=answers).status_code==201
    assert client.post(f"/api/surveys/{identifier}/responses",headers=csrf(client),json=answers).status_code==409
    assert client.get(f"/api/surveys/{identifier}/results").status_code==403
    login(client,"admin")
    result=client.get(f"/api/surveys/{identifier}/results").json()
    assert result["response_count"]==1
    assert result["questions"][0]["average"]==4


def test_administration_permissions_constraints_and_audit(client,university):
    login(client,"teacher")
    assert client.get("/api/admin/users").status_code==403
    login(client,"admin")
    assert client.delete(f"/api/admin/departments/{university['department'].id}",headers=csrf(client)).status_code==409
    result=client.post("/api/admin/users",headers=csrf(client),json={"name":"New Lecturer","email":"new@example.edu","password":PASSWORD,"role":"teacher"})
    assert result.status_code==201,result.text
    assert result.json()["role"]=="teacher"
    assert client.get("/api/admin/audit-logs").json()["total"]>=3
