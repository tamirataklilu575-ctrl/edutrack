"""Shared pytest settings and fixtures."""

import pytest

import app as app_module
from helpers import add_teacher, assign_classes, load_sample, login, register


@pytest.fixture(autouse=True)
def use_sqlite_for_tests(monkeypatch):
    """Always run tests on a temporary SQLite database, never on PostgreSQL."""
    monkeypatch.setattr(app_module, "DATABASE_URL", "")
    # A developer's own owner settings must never leak into the tests.
    monkeypatch.setattr(app_module, "OWNER_LOGIN", "")
    monkeypatch.setattr(app_module, "OWNER_PASSWORD", "")


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    """A fresh, empty database file for one test."""
    path = tmp_path / "test.db"
    monkeypatch.setattr(app_module, "DATABASE", path)
    app_module.init_db()
    app_module.app.config["TESTING"] = True
    return path


@pytest.fixture
def client(db_path):
    """A signed-out test client."""
    return app_module.app.test_client()


@pytest.fixture
def auth_client(client):
    """A client signed in as the admin of 'Test School', with sample students.

    The sample students get IDs 1 to 5 (Abebe is 1, Hana is 5).
    """
    register(client, "boss@example.com")
    login(client, "boss@example.com")
    load_sample(client)
    return client


@pytest.fixture
def admin_and_teacher(db_path):
    """Two signed-in clients from the same school: its admin and one teacher.

    The admin is boss@example.com and the teacher is teacher@example.com, who is
    assigned to Grade 9 section A only. The school has the sample students
    (IDs 1 to 5); only student 1 (Abebe) is in the teacher's class.
    """
    admin = app_module.app.test_client()
    teacher = app_module.app.test_client()

    register(admin, "boss@example.com")
    login(admin, "boss@example.com")
    load_sample(admin)
    add_teacher(admin, "teacher@example.com")
    assign_classes(admin, "teacher@example.com", 9, "Common", ["A"])
    login(teacher, "teacher@example.com")
    return admin, teacher


@pytest.fixture
def teacher_client(admin_and_teacher):
    """A client signed in as a teacher of the same school as the admin."""
    return admin_and_teacher[1]


@pytest.fixture
def two_schools(db_path):
    """Two signed-in admins from two different schools, each with sample data.

    Alice's students have IDs 1 to 5; Bob's have IDs 6 to 10. Both schools
    have students with the same names, which is exactly what makes mix-ups
    easy to spot.
    """
    alice = app_module.app.test_client()
    bob = app_module.app.test_client()

    register(alice, "alice@example.com", school="Alice School")
    login(alice, "alice@example.com")
    load_sample(alice)

    register(bob, "bob@example.com", school="Bob School")
    login(bob, "bob@example.com")
    load_sample(bob)

    return alice, bob


OWNER_LOGIN = "owner"
OWNER_PASSWORD = "ownerpass1"


@pytest.fixture
def owner_client(db_path, monkeypatch):
    """A client signed in as the platform owner."""
    monkeypatch.setattr(app_module, "OWNER_LOGIN", OWNER_LOGIN)
    monkeypatch.setattr(app_module, "OWNER_PASSWORD", OWNER_PASSWORD)
    app_module.init_db()

    owner = app_module.app.test_client()
    login(owner, OWNER_LOGIN, OWNER_PASSWORD)
    return owner
