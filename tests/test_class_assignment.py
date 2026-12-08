"""Tests that a teacher can use only the classes assigned to them.

In the shared fixture the teacher is assigned to Grade 9 section A. The sample
students are: 1 Abebe (9 A), 2 Meron (9 B), 3 Selam (10 B), 4 Dawit (11 Natural
Science A, inactive), and 5 Hana (12 Social Science C).
"""

import sqlite3

import app as app_module
from helpers import (
    add_teacher,
    assign_classes,
    attendance_data,
    login,
    marks_data,
    student_data,
    user_id_of,
)

OWN = "9|Common|A"
OTHER = "9|Common|B"


def new_client():
    return app_module.app.test_client()


def teacher_without_classes(admin, login_name="lonely@example.com"):
    """Create a teacher with no classes and return a client signed in as them."""
    add_teacher(admin, login_name)
    client = new_client()
    login(client, login_name)
    return client


def rows(db_path, sql):
    check = sqlite3.connect(db_path)
    try:
        return check.execute(sql).fetchall()
    finally:
        check.close()


# ------------------------------------------------------------ Seeing students


def test_teacher_sees_only_the_students_of_their_class(admin_and_teacher):
    _admin, teacher = admin_and_teacher
    page = teacher.get("/students").data

    assert b"Abebe Kebede" in page
    for name in (b"Meron Bekele", b"Selam Tadesse", b"Dawit Alemu", b"Hana Girma"):
        assert name not in page


def test_search_and_filters_cannot_reach_other_classes(admin_and_teacher):
    _admin, teacher = admin_and_teacher

    for url in ("/students?q=meron", "/students?grade=10", "/students?section=B",
                "/students?stream=Social+Science", "/students?q=hana&grade=12"):
        page = teacher.get(url).data
        assert b"No students found." in page, url


def test_student_count_and_pages_cover_only_own_classes(admin_and_teacher):
    _admin, teacher = admin_and_teacher
    assert b"1 student" in teacher.get("/students").data


def test_dashboard_counts_only_own_classes(admin_and_teacher):
    admin, teacher = admin_and_teacher

    teacher_page = teacher.get("/").data
    admin_page = admin.get("/").data

    assert b'<span class="card-value">1</span>' in teacher_page
    assert b'<span class="card-value">5</span>' in admin_page
    assert b"Meron Bekele" not in teacher_page


def test_dashboard_attendance_table_lists_only_own_classes(admin_and_teacher):
    _admin, teacher = admin_and_teacher
    page = teacher.get("/").data
    assert b"Grade 9 - A" in page
    assert b"Grade 9 - B" not in page
    assert b"Grade 12 Social Science - C" not in page


def test_teacher_cannot_open_report_cards_of_other_classes(admin_and_teacher):
    _admin, teacher = admin_and_teacher

    assert teacher.get("/students/1/report").status_code == 200
    for student_id in (2, 3, 4, 5):
        assert teacher.get(f"/students/{student_id}/report").status_code == 404


def test_teacher_has_no_way_to_edit_or_delete_students(admin_and_teacher):
    _admin, teacher = admin_and_teacher

    for url, data in (
        ("/students/1/edit", student_data()),
        ("/students/1/delete", {}),
        ("/students/add", student_data()),
    ):
        response = teacher.post(url, data=data, follow_redirects=True)
        assert b"do not have permission" in response.data, url


# ------------------------------------------------------------- Attendance


def test_attendance_starts_on_the_teachers_first_class(admin_and_teacher):
    _admin, teacher = admin_and_teacher
    page = teacher.get("/attendance").data
    assert b"Abebe Kebede" in page
    assert b"Meron Bekele" not in page


def test_attendance_page_refuses_another_class(admin_and_teacher):
    _admin, teacher = admin_and_teacher
    page = teacher.get("/attendance", query_string={"cls": OTHER}).data

    assert b"You are not assigned to that class." in page
    assert b"Meron Bekele" not in page
    assert b"Save Attendance" not in page


def test_attendance_cannot_be_saved_for_another_class(admin_and_teacher):
    admin, teacher = admin_and_teacher

    response = teacher.post(
        "/attendance",
        data={"cls": OTHER, "date": "2026-10-20", "status_2": "Absent"},
        follow_redirects=True,
    )

    assert b"You are not assigned to that class." in response.data
    assert b"Meron Bekele" not in admin.get("/export/attendance.csv").data


def test_other_classes_students_in_own_form_are_ignored(admin_and_teacher):
    admin, teacher = admin_and_teacher

    teacher.post("/attendance", data={
        "cls": OWN, "date": "2026-10-20", "status_1": "Present",
        "status_2": "Absent", "status_3": "Absent",
    })

    export = admin.get("/export/attendance.csv").data.decode("utf-8-sig")
    assert "Abebe Kebede" in export
    assert "Meron Bekele" not in export
    assert "Selam Tadesse" not in export


def test_teacher_can_take_attendance_for_the_assigned_class(admin_and_teacher):
    admin, teacher = admin_and_teacher
    response = teacher.post(
        "/attendance", data=attendance_data("Late"), follow_redirects=True
    )
    assert b"Attendance saved." in response.data
    assert "Late" in admin.get("/export/attendance.csv").data.decode("utf-8-sig")


def test_class_picker_offers_only_assigned_classes(admin_and_teacher):
    _admin, teacher = admin_and_teacher
    page = teacher.get("/attendance").data
    assert b'value="9|Common|A"' in page
    assert b'value="9|Common|B"' not in page
    assert b'name="grade"' not in page  # teachers do not get free choice


# ---------------------------------------------------------------------- Marks


def test_marks_page_refuses_another_class(admin_and_teacher):
    _admin, teacher = admin_and_teacher
    page = teacher.get("/marks", query_string={"cls": OTHER}).data
    assert b"You are not assigned to that class." in page
    assert b"Meron Bekele" not in page
    assert b"Save Marks" not in page


def test_marks_cannot_be_saved_for_another_class(admin_and_teacher):
    admin, teacher = admin_and_teacher

    response = teacher.post(
        "/marks",
        data={"cls": OTHER, "subject": "Mathematics", "term": "Semester 1", "score_2": "99"},
        follow_redirects=True,
    )

    assert b"You are not assigned to that class." in response.data
    assert b"99" not in admin.get("/export/marks.csv").data


def test_other_classes_scores_in_own_form_are_ignored(admin_and_teacher):
    admin, teacher = admin_and_teacher

    teacher.post("/marks", data=marks_data(score_1="85", score_2="11", score_3="22"))

    export = admin.get("/export/marks.csv").data.decode("utf-8-sig")
    assert "Abebe Kebede" in export
    assert "Meron Bekele" not in export
    assert "Selam Tadesse" not in export


def test_teacher_can_enter_marks_for_the_assigned_class(admin_and_teacher):
    admin, teacher = admin_and_teacher
    response = teacher.post("/marks", data=marks_data(), follow_redirects=True)
    assert b"Marks saved." in response.data
    assert b"85" in admin.get("/students/1/report?term=Semester+1").data


def test_teacher_cannot_use_a_senior_class_they_do_not_have(admin_and_teacher):
    _admin, teacher = admin_and_teacher
    page = teacher.get(
        "/marks", query_string={"cls": "12|Social Science|C"}
    ).data
    assert b"You are not assigned to that class." in page
    assert b"Hana Girma" not in page


# ----------------------------------------------------------- Reports and CSV


def test_class_report_refuses_another_class(admin_and_teacher):
    _admin, teacher = admin_and_teacher
    page = teacher.get("/class-report", query_string={"cls": OTHER}).data
    assert b"You are not assigned to that class." in page
    assert b"Meron Bekele" not in page


def test_class_report_works_for_the_assigned_class(admin_and_teacher):
    admin, teacher = admin_and_teacher
    teacher.post("/marks", data=marks_data(score_1="85"))
    page = teacher.get("/class-report", query_string={"cls": OWN}).data
    assert b"Abebe Kebede" in page
    assert b"85" in page


def test_class_report_csv_refuses_another_class(admin_and_teacher):
    _admin, teacher = admin_and_teacher

    response = teacher.get("/class-report/export.csv", query_string={"cls": OTHER})

    assert response.status_code == 302
    assert "/class-report" in response.headers["Location"]
    assert b"Meron" not in response.data


def test_class_report_csv_works_for_the_assigned_class(admin_and_teacher):
    _admin, teacher = admin_and_teacher
    response = teacher.get("/class-report/export.csv", query_string={"cls": OWN})
    assert response.status_code == 200
    assert "Abebe Kebede" in response.data.decode("utf-8-sig")


def test_whole_school_exports_stay_admin_only(admin_and_teacher):
    _admin, teacher = admin_and_teacher
    for url in ("/students/export.csv", "/export/marks.csv",
                "/export/attendance.csv", "/export"):
        response = teacher.get(url, follow_redirects=True)
        assert b"do not have permission" in response.data, url


# ------------------------------------------------------- Several / no classes


def test_a_teacher_can_have_several_classes(admin_and_teacher):
    admin, teacher = admin_and_teacher
    assign_classes(admin, "teacher@example.com", 9, "Common", ["B"])
    assign_classes(admin, "teacher@example.com", 12, "Social Science", ["C"])

    page = teacher.get("/students").data
    assert b"Abebe Kebede" in page
    assert b"Meron Bekele" in page
    assert b"Hana Girma" in page
    assert b"Selam Tadesse" not in page
    assert teacher.get("/students/5/report").status_code == 200


def test_removing_a_class_takes_effect_at_once(admin_and_teacher):
    admin, teacher = admin_and_teacher
    assign_classes(admin, "teacher@example.com", 9, "Common", ["B"])
    assert b"Meron Bekele" in teacher.get("/students").data

    admin.post(
        f"/users/{user_id_of('teacher@example.com')}/classes/remove", data={"cls": OTHER}
    )

    assert b"Meron Bekele" not in teacher.get("/students").data
    assert teacher.get("/students/2/report").status_code == 404


def test_teacher_without_classes_sees_nothing(admin_and_teacher):
    admin, _teacher = admin_and_teacher
    lonely = teacher_without_classes(admin)

    students = lonely.get("/students").data
    assert b"Abebe Kebede" not in students
    assert b"You have no classes assigned yet." in students
    assert b"You have no classes assigned yet." in lonely.get("/").data
    assert b"You have no classes assigned yet." in lonely.get("/attendance").data
    assert b"You have no classes assigned yet." in lonely.get("/marks").data
    assert b"You have no classes assigned yet." in lonely.get("/class-report").data
    assert lonely.get("/students/1/report").status_code == 404


def test_teacher_without_classes_cannot_save_anything(admin_and_teacher):
    admin, _teacher = admin_and_teacher
    lonely = teacher_without_classes(admin)

    lonely.post("/attendance", data=attendance_data("Absent"))
    lonely.post("/marks", data=marks_data())

    assert b"Abebe Kebede" not in admin.get("/export/attendance.csv").data
    assert b"85" not in admin.get("/export/marks.csv").data


def test_admin_still_sees_every_class(admin_and_teacher):
    admin, _teacher = admin_and_teacher
    page = admin.get("/students").data
    for name in (b"Abebe Kebede", b"Meron Bekele", b"Selam Tadesse", b"Hana Girma"):
        assert name in page
    assert b'name="grade"' in admin.get("/attendance").data


def test_assigned_teacher_and_admin_see_the_same_marks(admin_and_teacher):
    admin, teacher = admin_and_teacher
    admin.post("/marks", data=marks_data(score_1="64"))
    page = teacher.get("/marks", query_string={"cls": OWN, "subject": "Mathematics"}).data
    assert b'value="64"' in page


# ------------------------------------------------- Managing assignments (admin)


def test_assignment_page_lists_assigned_classes(admin_and_teacher):
    admin, _teacher = admin_and_teacher
    page = admin.get(f"/users/{user_id_of('teacher@example.com')}/classes").data
    assert b"Grade 9 - A" in page
    assert b"Assign classes" in page


def test_users_page_shows_the_number_of_classes(admin_and_teacher):
    admin, _teacher = admin_and_teacher
    assign_classes(admin, "teacher@example.com", 9, "Common", ["B", "C"])
    assert b"3 assigned" in admin.get("/users").data


def test_several_sections_can_be_assigned_at_once(admin_and_teacher, db_path):
    admin, _teacher = admin_and_teacher
    response = assign_classes(admin, "teacher@example.com", 10, "Common", ["A", "B", "J"])
    assert response.status_code == 302

    stored = rows(db_path, "SELECT grade, stream, section FROM teacher_classes ORDER BY grade, section")
    assert (10, "Common", "J") in stored
    assert len(stored) == 4  # 9 A (fixture) plus three new ones


def test_assigning_the_same_class_twice_is_reported(admin_and_teacher, db_path):
    admin, _teacher = admin_and_teacher
    response = admin.post(
        f"/users/{user_id_of('teacher@example.com')}/classes/add",
        data={"grade": "9", "stream": "Common", "sections": ["A"]},
        follow_redirects=True,
    )
    assert b"already assigned" in response.data
    assert rows(db_path, "SELECT COUNT(*) FROM teacher_classes") == [(1,)]


def test_a_stream_that_does_not_fit_the_grade_is_corrected(admin_and_teacher, db_path):
    admin, _teacher = admin_and_teacher
    assign_classes(admin, "teacher@example.com", 9, "Social Science", ["D"])
    assign_classes(admin, "teacher@example.com", 11, "Common", ["E"])

    stored = rows(db_path, "SELECT grade, stream, section FROM teacher_classes")
    assert (9, "Common", "D") in stored
    assert (11, "Natural Science", "E") in stored
    assert (9, "Social Science", "D") not in stored


def test_assigning_needs_a_valid_section(admin_and_teacher, db_path):
    admin, _teacher = admin_and_teacher
    for sections in ([], ["Z"], ["K"]):
        response = admin.post(
            f"/users/{user_id_of('teacher@example.com')}/classes/add",
            data={"grade": "9", "stream": "Common", "sections": sections},
            follow_redirects=True,
        )
        assert b"Choose at least one section." in response.data
    assert rows(db_path, "SELECT COUNT(*) FROM teacher_classes") == [(1,)]


def test_removing_with_a_bad_value_is_refused(admin_and_teacher):
    admin, _teacher = admin_and_teacher
    response = admin.post(
        f"/users/{user_id_of('teacher@example.com')}/classes/remove",
        data={"cls": "nonsense"},
        follow_redirects=True,
    )
    assert b"That class is not valid." in response.data


def test_admins_cannot_be_assigned_classes(admin_and_teacher):
    admin, _teacher = admin_and_teacher
    response = admin.get(f"/users/{user_id_of('boss@example.com')}/classes", follow_redirects=True)
    assert b"Only teachers are assigned to classes" in response.data


def test_teachers_cannot_manage_assignments(admin_and_teacher):
    _admin, teacher = admin_and_teacher
    tid = user_id_of("teacher@example.com")

    for url, data in (
        (f"/users/{tid}/classes/add", {"grade": "9", "stream": "Common", "sections": ["B"]}),
        (f"/users/{tid}/classes/remove", {"cls": OWN}),
    ):
        response = teacher.post(url, data=data, follow_redirects=True)
        assert b"do not have permission" in response.data, url
    assert b"Meron Bekele" not in teacher.get("/students").data

    page = teacher.get(f"/users/{tid}/classes", follow_redirects=True)
    assert b"do not have permission" in page.data


def test_one_schools_admin_cannot_assign_another_schools_teacher(two_schools, db_path):
    alice, bob = two_schools
    add_teacher(alice, "alice.teacher@example.com")
    tid = user_id_of("alice.teacher@example.com")

    assert bob.get(f"/users/{tid}/classes").status_code == 404
    assert bob.post(f"/users/{tid}/classes/add",
                    data={"grade": "9", "stream": "Common", "sections": ["A"]}).status_code == 404
    assert bob.post(f"/users/{tid}/classes/remove", data={"cls": OWN}).status_code == 404
    assert rows(db_path, "SELECT COUNT(*) FROM teacher_classes") == [(0,)]


def test_teachers_classes_do_not_reach_other_schools(two_schools):
    alice, bob = two_schools
    add_teacher(alice, "alice.teacher@example.com")
    assign_classes(alice, "alice.teacher@example.com", 9, "Common", ["A"])

    teacher = new_client()
    login(teacher, "alice.teacher@example.com")
    page = teacher.get("/students").data

    assert b"Abebe Kebede" in page
    assert teacher.get("/students/6/report").status_code == 404  # Bob's Abebe


# ------------------------------------------------------------ Deleting accounts


def test_admin_deletes_a_teacher(admin_and_teacher, db_path):
    admin, teacher = admin_and_teacher
    tid = user_id_of("teacher@example.com")

    response = admin.post(f"/users/{tid}/delete", follow_redirects=True)

    assert b"Account deleted for teacher@example.com." in response.data
    assert b"teacher@example.com" not in admin.get("/users").data
    assert rows(db_path, "SELECT COUNT(*) FROM users WHERE login = 'teacher@example.com'") == [(0,)]
    assert b"Invalid login or password." in login(new_client(), "teacher@example.com").data
    assert teacher.get("/students").status_code == 302  # open session ended


def test_deleting_a_teacher_removes_their_class_assignments(admin_and_teacher, db_path):
    admin, _teacher = admin_and_teacher
    assign_classes(admin, "teacher@example.com", 9, "Common", ["B", "C"])
    assert rows(db_path, "SELECT COUNT(*) FROM teacher_classes") == [(3,)]

    admin.post(f"/users/{user_id_of('teacher@example.com')}/delete")

    assert rows(db_path, "SELECT COUNT(*) FROM teacher_classes") == [(0,)]


def test_deleting_a_teacher_keeps_the_school_data(admin_and_teacher):
    admin, teacher = admin_and_teacher
    teacher.post("/marks", data=marks_data(score_1="77"))

    admin.post(f"/users/{user_id_of('teacher@example.com')}/delete")

    assert b"77" in admin.get("/export/marks.csv").data
    assert b"Abebe Kebede" in admin.get("/students").data


def test_admin_cannot_delete_themselves(admin_and_teacher):
    admin, _teacher = admin_and_teacher
    response = admin.post(f"/users/{user_id_of('boss@example.com')}/delete", follow_redirects=True)
    assert b"cannot delete your own account" in response.data
    assert admin.get("/students").status_code == 200


def test_teacher_cannot_delete_accounts(admin_and_teacher):
    _admin, teacher = admin_and_teacher
    response = teacher.post(
        f"/users/{user_id_of('boss@example.com')}/delete", follow_redirects=True
    )
    assert b"do not have permission" in response.data
    assert login(new_client(), "boss@example.com").status_code == 302


def test_admin_cannot_delete_an_account_of_another_school(two_schools):
    alice, bob = two_schools
    assert alice.post(f"/users/{user_id_of('bob@example.com')}/delete").status_code == 404
    assert login(new_client(), "bob@example.com").status_code == 302
