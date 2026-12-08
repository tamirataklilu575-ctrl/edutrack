"""The school's structure: grades, streams, sections, and subjects.

A *class* is a grade, a stream, and a section, for example "Grade 11 Natural
Science, section B". Grades 9 and 10 share a common curriculum (stream
"Common"). Grades 11 and 12 split into Natural Science and Social Science.
"""

GRADES = (9, 10, 11, 12)
SECTIONS = tuple("ABCDEFGHIJ")

COMMON = "Common"
NATURAL = "Natural Science"
SOCIAL = "Social Science"
SENIOR_STREAMS = (NATURAL, SOCIAL)
ALL_STREAMS = (COMMON, NATURAL, SOCIAL)

COMMON_SUBJECTS = (
    "Amharic",
    "English",
    "Mathematics",
    "Physics",
    "Chemistry",
    "Biology",
    "History",
    "Geography",
    "Citizenship",
    "Economics",
    "HPE",
    "IT",
    "Native Language",
)
NATURAL_SUBJECTS = (
    "English",
    "Mathematics",
    "Physics",
    "Chemistry",
    "Biology",
    "IT",
    "Agriculture",
)
SOCIAL_SUBJECTS = (
    "English",
    "Mathematics",
    "History",
    "Geography",
    "Economics",
    "IT",
)

SUBJECTS_BY_STREAM = {
    COMMON: COMMON_SUBJECTS,
    NATURAL: NATURAL_SUBJECTS,
    SOCIAL: SOCIAL_SUBJECTS,
}


def is_senior(grade):
    """Grades 11 and 12 have streams."""
    return grade in (11, 12)


def streams_for(grade):
    """Return the streams a grade can have."""
    return SENIOR_STREAMS if is_senior(grade) else (COMMON,)


def subjects_for(grade, stream):
    """Return the subjects taught in one grade and stream."""
    _grade, stream, _section = normalize_class(grade, stream, "A")
    return SUBJECTS_BY_STREAM[stream]


def normalize_class(grade, stream, section):
    """Turn possibly invalid input into a valid (grade, stream, section).

    A bad grade becomes 9, a stream that does not fit the grade becomes that
    grade's first stream, and a bad section becomes "A". Used for page filters,
    where a wrong value should show a sensible page rather than an error.
    """
    try:
        grade = int(grade)
    except (TypeError, ValueError):
        grade = 9
    if grade not in GRADES:
        grade = 9

    if stream not in streams_for(grade):
        stream = streams_for(grade)[0]

    if section not in SECTIONS:
        section = "A"

    return grade, stream, section


def is_valid_class(grade, stream, section):
    """Return True only for a real class (no guessing or fixing)."""
    return (
        isinstance(grade, int)
        and grade in GRADES
        and stream in streams_for(grade)
        and section in SECTIONS
    )


def class_value(grade, stream, section):
    """Return a class as text for a form field, such as "11|Natural Science|B"."""
    return f"{grade}|{stream}|{section}"


def parse_class_value(value):
    """Read the text made by class_value(). Returns a tuple, or None if invalid."""
    if not isinstance(value, str):
        return None
    parts = value.split("|")
    if len(parts) != 3:
        return None
    try:
        grade = int(parts[0])
    except ValueError:
        return None
    candidate = (grade, parts[1], parts[2])
    return candidate if is_valid_class(*candidate) else None


def class_label(grade, stream, section):
    """Return a readable name, such as "Grade 11 Natural Science - B"."""
    if is_senior(grade):
        return f"Grade {grade} {stream} - {section}"
    return f"Grade {grade} - {section}"


def curriculum_for_pages():
    """Return the structure as plain data, for the small script on the pages."""
    return {
        "streams": {str(g): list(streams_for(g)) for g in GRADES},
        "subjects": {
            f"{g}|{s}": list(SUBJECTS_BY_STREAM[s])
            for g in GRADES
            for s in streams_for(g)
        },
    }
