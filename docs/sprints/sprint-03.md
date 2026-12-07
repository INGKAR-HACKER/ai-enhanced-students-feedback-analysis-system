# Sprint 3 — Core role modules

Objective: connect student, teacher and administrator workflows to the persistent API.

Completed: role-specific navigation; public and authentication screens; student enrolled/available course views; enrollment/withdrawal; five-category feedback form, editing and history; anonymous staff serialization; teacher-scoped courses and feedback; administrator user provisioning, faculties, departments, semesters, courses, semester teaching assignments and enrollment management; moderation with reasons; survey question creation and validated responses; aggregate survey results; owner-scoped notifications; profiles, theme, password and policy settings; persistent audit logs. Initial dashboards aggregate PostgreSQL records.

Checks: 11 PostgreSQL tests passed in 2.32 seconds. Added actual API workflows for enrollment capacity, ownership, duplicate feedback, editing, anonymous identifier removal, cross-teacher rejection, moderation visibility, invalid and duplicate survey responses, staff provisioning and relational deletion constraints. The shared test session needed explicit rollback after each request; production request sessions already had rollback handling. This was corrected in the test fixture.

Seed execution: local development database now contains 100 synthetic students, 20 teachers, 30 courses, 5 departments, 3 semesters, 90 offerings, 1,500 enrollments and 600 feedback records. No synthetic AI analysis was inserted. Seed execution requires an explicit generated password and an empty users table.

Review: main workflow forms call backend APIs; writes are transactional. Deleting referenced academic records is rejected. Staff account deactivation revokes active sessions. Advanced AI and report navigation is completed in Sprints 4–5; browser verification is recorded there.

Retrospective: serialized responses should be deliberately role-specific; omitting identity fields is safer than relying on UI hiding. Semester offerings preserve historical academic assignments.
