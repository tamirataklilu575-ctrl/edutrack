"""Tests for grades, streams, sections, and subjects."""

import pytest

from classes import (
    COMMON,
    COMMON_SUBJECTS,
    GRADES,
    NATURAL,
    NATURAL_SUBJECTS,
    SECTIONS,
    SOCIAL,
    SOCIAL_SUBJECTS,
    class_label,
    class_value,
    curriculum_for_pages,
    is_valid_class,
    normalize_class,
    parse_class_value,
    streams_for,
    subjects_for,
)
from helpers import marks_data, student_data


# ------------------------------------------------------------- Structure


def test_grades_and_sections():
    assert GRADES == (9, 10, 11, 12)
    assert SECTIONS == ("A", "B", "C", "D", "E", "F", "G", "H", "I", "J")


def test_only_senior_grades_have_streams():
    assert streams_for(9) == (COMMON,)
    assert streams_for(10) == (COMMON,)
    assert streams_for(11) == (NATURAL, SOCIAL)
    assert streams_for(12) == (NATURAL, SOCIAL)


def test_subject_lists_match_the_curriculum():
    assert len(COMMON_SUBJECTS) == 13
    assert "Native Language" in COMMON_SUBJECTS
    assert NATURAL_SUBJECTS == (
        "English", "Mathematics", "Physics", "Chemistry", "Biology", "IT", "Agriculture",
    )
    assert SOCIAL_SUBJECTS == (
        "English", "Mathematics", "History", "Geography", "Economics", "IT",
    )


@pytest.mark.parametrize("grade", [9, 10])
def test_junior_grades_use_the_common_subjects(grade):
    assert subjects_for(grade, COMMON) == COMMON_SUBJECTS


@pytest.mark.parametrize("grade", [11, 12])
def test_senior_subjects_depend_on_the_stream(grade):
    assert subjects_for(grade, NATURAL) == NATURAL_SUBJECTS
    assert subjects_for(grade, SOCIAL) == SOCIAL_SUBJECTS


def test_subjects_for_a_mismatched_stream_uses_the_grades_own():
    assert subjects_for(9, NATURAL) == COMMON_SUBJECTS
    assert subjects_for(11, COMMON) == NATURAL_SUBJECTS


def test_natural_science_has_no_social_only_subjects():
    for subject in ("Economics", "History", "Geography"):
        assert subject not in NATURAL_SUBJECTS
    for subject in ("Physics", "Chemistry", "Biology", "Agriculture"):
        assert subject not in SOCIAL_SUBJECTS


# --------------------------------------------------------- Helper functions


def test_normalize_class_fixes_bad_values():
    assert normalize_class("99", "x", "Z") == (9, COMMON, "A")
    assert normalize_class(None, None, None) == (9, COMMON, "A")
    assert normalize_class("9", NATURAL, "C") == (9, COMMON, "C")
    assert normalize_class("11", COMMON, "J") == (11, NATURAL, "J")
    assert normalize_class("12", SOCIAL, "B") == (12, SOCIAL, "B")


def test_is_valid_class():
    assert is_valid_class(11, NATURAL, "B")
    assert is_valid_class(9, COMMON, "J")
    assert not is_valid_class(9, NATURAL, "A")
    assert not is_valid_class(11, COMMON, "A")
    assert not is_valid_class(9, COMMON, "K")
    assert not is_valid_class(8, COMMON, "A")
    assert not is_valid_class("9", COMMON, "A")


def test_class_value_round_trip():
    for grade in GRADES:
        for stream in streams_for(grade):
            for section in SECTIONS:
                value = class_value(grade, stream, section)
                assert parse_class_value(value) == (grade, stream, section)


@pytest.mark.parametrize(
    "bad", ["", "9|Common", "9|Common|A|x", "x|Common|A", "9|Natural Science|A", "9|Common|K", None, 9]
)
def test_parse_class_value_rejects_bad_input(bad):
    assert parse_class_value(bad) is None


def test_class_labels():
    assert class_label(9, COMMON, "A") == "Grade 9 - A"
    assert class_label(11, NATURAL, "B") == "Grade 11 Natural Science - B"


def test_curriculum_data_for_the_page_script():
    data = curriculum_for_pages()
    assert data["streams"]["9"] == [COMMON]
    assert data["streams"]["12"] == [NATURAL, SOCIAL]
    assert "Agriculture" in data["subjects"]["11|Natural Science"]
    assert "Agriculture" not in data["subjects"]["11|Social Science"]
    assert len(data["subjects"]) == 6  # 2 common grades + 2 grades x 2 streams


# ----------------------------------------------------- Student form rules


def test_senior_student_needs_a_stream(auth_client):
    response = auth_client.post(
        "/students/add", data=student_data(grade="11", stream="Common")
    )
    assert b"Please choose Natural Science or Social Science." in response.data


def test_junior_student_cannot_have_a_stream(auth_client):
    response = auth_client.post(
        "/students/add", data=student_data(grade="9", stream="Natural Science")
    )
    assert b"Grades 9 and 10 have no stream." in response.data


def test_all_ten_sections_are_allowed(auth_client):
    for section in SECTIONS:
        response = auth_client.post(
            "/students/add",
            data=student_data(name=f"Section {section} Student", section=section),
            follow_redirects=True,
        )
        assert b"Student added successfully!" in response.data


def test_section_k_is_rejected(auth_client):
    response = auth_client.post("/students/add", data=student_data(section="K"))
    assert b"Please choose a section from A to J." in response.data


def test_senior_student_is_saved_with_the_stream(auth_client):
    auth_client.post(
        "/students/add",
        data=student_data(name="Nat Student", grade="12", stream="Natural Science", section="G"),
    )
    page = auth_client.get("/students?stream=Natural+Science&section=G").data
    assert b"Nat Student" in page
    assert b"Abebe Kebede" not in page


def test_student_filters_by_stream_and_section(auth_client):
    page = auth_client.get("/students?stream=Social+Science").data
    assert b"Hana Girma" in page
    assert b"Dawit Alemu" not in page

    page = auth_client.get("/students?section=B").data
    assert b"Meron Bekele" in page and b"Selam Tadesse" in page
    assert b"Abebe Kebede" not in page


def test_editing_a_student_into_a_senior_grade_needs_a_stream(auth_client):
    bad = auth_client.post(
        "/students/1/edit", data=student_data(grade="11", stream="Common")
    )
    assert b"Please choose Natural Science or Social Science." in bad.data

    good = auth_client.post(
        "/students/1/edit",
        data=student_data(grade="11", stream="Social Science"),
        follow_redirects=True,
    )
    assert b"Student updated successfully!" in good.data


# ------------------------------------------------- Subjects on the pages


def test_marks_page_offers_only_the_subjects_of_the_class(auth_client):
    natural = auth_client.get("/marks?grade=11&stream=Natural+Science&section=A").data
    assert b'value="Agriculture"' in natural
    assert b'value="Physics"' in natural
    assert b'value="Economics"' not in natural
    assert b'value="Amharic"' not in natural

    social = auth_client.get("/marks?grade=12&stream=Social+Science&section=C").data
    assert b'value="Economics"' in social
    assert b'value="Physics"' not in social
    assert b'value="Agriculture"' not in social


def test_marks_page_for_junior_grades_has_all_thirteen_subjects(auth_client):
    page = auth_client.get("/marks?grade=9&section=A").data
    for subject in COMMON_SUBJECTS:
        assert f'value="{subject}"'.encode() in page
    assert b'value="Agriculture"' not in page


def test_marks_can_be_saved_for_a_senior_subject(auth_client):
    response = auth_client.post(
        "/marks",
        data={
            "grade": "12",
            "stream": "Social Science",
            "section": "C",
            "subject": "Economics",
            "term": "Semester 1",
            "score_5": "88",
        },
        follow_redirects=True,
    )
    assert b"Marks saved." in response.data
    assert b"Average: 88.0" in response.data


def test_a_subject_the_class_does_not_study_is_refused(auth_client):
    response = auth_client.post(
        "/marks", data=marks_data(subject="Agriculture"), follow_redirects=True
    )
    assert b"That subject is not taught in this class." in response.data
    assert b"Agriculture" not in auth_client.get("/export/marks.csv").data


def test_report_card_lists_the_subjects_of_the_students_class(auth_client):
    # An active Grade 11 Natural Science student (ID 6), with one mark so the
    # subject table is shown. (Dawit, ID 4, is inactive and cannot get marks.)
    auth_client.post("/students/add", data=student_data(
        name="Nat Student", grade="11", stream="Natural Science", section="A"))
    auth_client.post("/marks", data={
        "grade": "11", "stream": "Natural Science", "section": "A",
        "subject": "Physics", "term": "Semester 1", "score_6": "70",
    })
    page = auth_client.get("/students/6/report?term=Semester+1").data
    assert b"<td>Agriculture</td>" in page
    assert b"<td>Physics</td>" in page
    assert b"<td>Economics</td>" not in page
    assert b"<td>Amharic</td>" not in page
    assert b"Grade 11 Natural Science - A" in page

    auth_client.post("/marks", data=marks_data())
    junior = auth_client.get("/students/1/report?term=Semester+1").data
    assert b"<td>Native Language</td>" in junior
    assert b"<td>Agriculture</td>" not in junior


def test_class_report_columns_follow_the_class(auth_client):
    auth_client.post("/students/add", data=student_data(
        name="Nat Student", grade="11", stream="Natural Science", section="A"))
    natural = auth_client.get("/class-report?grade=11&stream=Natural+Science&section=A").data
    assert b'<th class="num">Agriculture</th>' in natural
    assert b'<th class="num">Economics</th>' not in natural

    social = auth_client.get("/class-report?grade=12&stream=Social+Science&section=C").data
    assert b'<th class="num">Economics</th>' in social
    assert b'<th class="num">Physics</th>' not in social


def test_class_report_csv_headers_follow_the_class(auth_client):
    response = auth_client.get(
        "/class-report/export.csv?grade=12&stream=Social+Science&section=C"
    )
    header = response.data.decode("utf-8-sig").splitlines()[0]
    assert header == "Rank,Name," + ",".join(SOCIAL_SUBJECTS) + ",Total,Average,Remark,Result"
    assert "grade12_Social-Science_C" in response.headers["Content-Disposition"]


def test_average_uses_only_the_subjects_of_the_class(auth_client):
    # Student 5 (Grade 12 Social Science) gets Economics 90 and English 70.
    for subject, score in (("Economics", "90"), ("English", "70")):
        auth_client.post("/marks", data={
            "grade": "12", "stream": "Social Science", "section": "C",
            "subject": subject, "term": "Semester 1", "score_5": score,
        })
    page = auth_client.get("/students/5/report?term=Semester+1").data
    assert b"80.0" in page


def test_pages_include_the_curriculum_data_for_the_script(auth_client):
    page = auth_client.get("/marks").data
    assert b'id="curriculum"' in page
    assert b"class-picker.js" in page
