"""Integration tests for FastAPI backend endpoints powering the Flutter UI."""

from fastapi.testclient import TestClient

from api import app


def test_api_status_auth_student_and_instructor_flows():
    with TestClient(app) as client:
        st_resp = client.get("/api/status")
        assert st_resp.status_code == 200
        assert len(st_resp.json()["concepts"]) == 5

        accounts = client.get("/api/sample-accounts").json()
        assert len(accounts) >= 4

        # Student login
        bad = client.post("/api/auth/student", json={"handle": "CS-01", "pin": "0000"})
        assert bad.status_code == 401
        ok = client.post("/api/auth/student", json={"handle": "CS-01", "pin": "1234"})
        assert ok.status_code == 200
        assert ok.json()["student"]["id"] == "CS-01"

        # Dashboard + adaptive cycle + lesson + tracer
        dash = client.get("/api/student/CS-01/dashboard")
        assert dash.status_code == 200
        assert "readiness" in dash.json()

        cycle = client.post("/api/student/CS-01/cycle", json={"concept": "recursion", "lang": "tanglish", "offline": True})
        assert cycle.status_code == 200
        assert "trace" in cycle.json() and len(cycle.json()["traces"]) >= 3

        # Start & submit practice drill
        qstart = client.post("/api/student/CS-01/quiz/start", json={"concept": "loops", "mode": "drill"})
        assert qstart.status_code == 200
        qs = qstart.json()["questions"]
        assert len(qs) == 3
        assert "correct_option" not in qs[0]

        qsub = client.post(
            "/api/student/CS-01/quiz/submit",
            json={
                "concept": "loops",
                "mode": "drill",
                "question_ids": [q["id"] for q in qs],
                "answers": {q["id"]: "A" for q in qs},
                "lang": "en",
                "offline": True,
            },
        )
        assert qsub.status_code == 200
        assert "grade" in qsub.json()

        # Docs search
        hits = client.get("/api/docs/search?q=recursion").json()
        assert len(hits) >= 1

        # Instructor flows
        flogin = client.post("/api/auth/instructor", json={"username": "faculty", "password": "gapfinder-faculty-demo"})
        assert flogin.status_code == 200
        summary = client.get("/api/instructor/summary")
        assert summary.status_code == 200
        assert len(summary.json()["students"]) >= 4

        rule_check = client.post("/api/instructor/system/check-rule")
        assert rule_check.status_code == 200
        assert rule_check.json()["enforced_agent"] == "faculty_assistant"

        # Materials
        assert client.get("/api/materials/sheet/recursion?lang=en&key=true").status_code == 200
        assert client.get("/api/materials/booklet?lang=tanglish").status_code == 200
        assert client.get("/api/materials/csv/cohort").status_code == 200
        assert client.get("/api/materials/csv/errors").status_code == 200
