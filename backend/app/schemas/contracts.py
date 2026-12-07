from datetime import date
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Register(Contract):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class Login(Contract):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class Forgot(Contract):
    email: EmailStr


class Reset(Contract):
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=12, max_length=128)


class Profile(Contract):
    name: str = Field(min_length=2, max_length=100)
    bio: str = Field(default="", max_length=2000)
    language: Literal["en", "ru", "kk"] = "en"
    theme: Literal["light", "dark", "system"] = "light"


class ChangePassword(Contract):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)


class UserCreate(Register):
    role: Literal["student", "teacher", "admin"]
    department_id: str | None = None


class UserUpdate(Contract):
    name: str = Field(min_length=2, max_length=100)
    role: Literal["student", "teacher", "admin"]
    active: bool
    department_id: str | None = None


class FacultyInput(Contract):
    name: str = Field(min_length=2, max_length=150)


class DepartmentInput(FacultyInput):
    faculty_id: str


class SemesterInput(FacultyInput):
    starts_on: date
    ends_on: date
    enrollment_open: bool = True
    feedback_open: bool = True

    @model_validator(mode="after")
    def dates(self):
        if self.ends_on < self.starts_on:
            raise ValueError("End date must follow start date")
        return self


class CourseInput(FacultyInput):
    code: str = Field(min_length=2, max_length=30, pattern=r"^[A-Za-z0-9 -]+$")
    department_id: str
    description: str = Field(default="", max_length=4000)
    credits: int = Field(default=3, ge=1, le=30)


class OfferingInput(Contract):
    course_id: str
    teacher_id: str
    semester_id: str
    capacity: int = Field(default=100, ge=1, le=10000)


class EnrollmentInput(Contract):
    offering_id: str
    student_id: str | None = None


class Rating(Contract):
    category_id: str
    score: int = Field(ge=1, le=5, strict=True)


class FeedbackInput(Contract):
    enrollment_id: str
    body: str = Field(min_length=10, max_length=5000)
    anonymous: bool = True
    ratings: list[Rating] = Field(min_length=5, max_length=5)


class Moderation(Contract):
    status: Literal["approved", "hidden", "pending"]
    reason: str = Field(min_length=3, max_length=500)


class QuestionInput(Contract):
    prompt: str = Field(min_length=3, max_length=500)
    kind: Literal["text", "rating", "choice"]
    required: bool = True
    options: list[str] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def valid_options(self):
        if self.kind == "choice" and (len(self.options) < 2 or len(set(self.options)) != len(self.options) or any(not x.strip() or len(x) > 200 for x in self.options)):
            raise ValueError("Choice questions require at least two distinct nonempty options")
        if self.kind != "choice" and self.options:
            raise ValueError("Only choice questions accept options")
        return self


class SurveyInput(Contract):
    title: str = Field(min_length=3, max_length=150)
    description: str = Field(default="", max_length=3000)
    closes_on: date | None = None
    questions: list[QuestionInput] = Field(min_length=1, max_length=30)


class SurveyUpdate(Contract):
    title: str = Field(min_length=3, max_length=150)
    description: str = Field(default="", max_length=3000)
    active: bool
    closes_on: date | None = None


class SurveySubmission(Contract):
    answers: dict[str, str | int] = Field(max_length=30)


class SettingsInput(Contract):
    feedback_edit_days: int = Field(ge=0, le=90)
    moderation_required: bool
    ai_minimum_feedback: int = Field(ge=3, le=50)


class SummaryRequest(Contract):
    offering_id: str
