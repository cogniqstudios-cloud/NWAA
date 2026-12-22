import tempfile, unittest, secrets, re
from app import create_app, initialise
from course import demo
from database import db
from database.models import (
    User,
    Assessment,
    Question,
    ModuleProgress,
    QuizAttempt,
    AssessmentAnswer,
    utcnow,
)


class Academy(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.app = create_app("testing", self.temp.name)
        self.app.config["WTF_CSRF_ENABLED"] = False
        self.pw = secrets.token_urlsafe()
        with self.app.app_context():
            initialise()
            initialise()
            demo()
            for i, role in enumerate(("owner", "trainee", "trainee", "instructor")):
                u = User(username="test" + str(i), role=role, status="active")
                u.set_password(self.pw)
                db.session.add(u)
            db.session.commit()
        self.owner = self.login(0)
        self.c = self.login(1)

    def login(self, n):
        c = self.app.test_client()
        assert (
            c.post(
                "/login", data=dict(username="test" + str(n), password=self.pw)
            ).status_code
            == 303
        )
        return c

    def test_approval(self):
        o = self.owner
        assert o.get("/staff").status_code == 200
        assert (
            o.post(
                "/staff/import",
                data={
                    "Roblox Username": "OliverTest",
                    "Discord ID": "123456789123456789",
                },
            ).status_code
            == 303
        )
        assert o.get("/staff/5").status_code == 200
        link = o.post("/staff/5", data=dict(action="invite")).text
        code = re.search("/activate#([a-zA-Z0-9_-]+)", link)[1]
        c = self.app.test_client()
        assert c.get("/activate").status_code == 200
        data = dict(code=code, password=self.pw, confirm=self.pw)
        assert c.post("/activate", data=data).status_code == 303
        assert c.post("/activate", data=data).status_code == 400
        assert (
            c.post(
                "/login", data=dict(username="OliverTest", password=self.pw)
            ).status_code
            == 303
        )
        assert (
            o.post(
                "/staff/5", data=dict(action="status", status="suspended")
            ).status_code
            == 303
        )
        assert c.get("/dashboard").status_code == 302

    def test_roleplay(self):
        c = self.owner
        assert self.c.get("/sim").status_code == 403
        assert c.get("/sim?example=1").status_code == 200
        assert (
            c.post(
                "/sim",
                data=dict(
                    action="save", title="Demo", Dispatch="Hello", Diagnosis="secret"
                ),
            ).status_code
            == 303
        )
        assert (
            c.post("/sim", data=dict(action="start", case=1, candidate=2)).status_code
            == 303
        )
        path = "/sim/1"
        assert c.get(path).status_code == 200
        assert self.login(3).get(path).status_code == 404
        assert (
            c.post(
                path,
                data=dict(action="match", key="Dispatch", question="hi", revision=0),
            ).status_code
            == 200
        )
        for i, action in enumerate(["update", "speak", "pause", "resume", "end"]):
            assert (
                c.post(
                    path,
                    data=dict(
                        action=action,
                        revision=i,
                        spoken="Testing",
                        question="Hi",
                        change="Maintain",
                        notes="secret",
                    ),
                ).status_code
                == 303
            )
        assert "secret" not in c.get(path + "?export=spoken").text
        assert "Testing" in c.get(path + "?export=spoken").text

    def test_course(self):
        c = self.c
        o = self.owner
        assert c.get("/dashboard").status_code == 200
        assert c.get("/modules").status_code == 200
        assert c.get("/modules/2/1").status_code == 403
        assert c.post("/theory").status_code == 403
        for n in range(1, 12):
            p = f"/modules/{n}/"
            assert c.get(p + "1").status_code == 200
            assert c.get(p + "2").status_code == 409
            assert c.post(p + "1", data=dict(action="next")).status_code == 303
            for score in ([7, 8] if n == 1 else [8]):
                quiz = c.post(p + "2", data=dict(action="finish"))
                token = re.search('name="token" value="([^"]+)"', quiz.text)[1]
                answers = {
                    str((n - 1) * 10 + i): "Private" if i <= score else "Public"
                    for i in range(1, 11)
                }
                data = dict(action="submit", token=token, **answers)
                assert c.post(p + "2", data=data).status_code == 303
                assert c.post(p + "2", data=data).status_code in (403, 409)
                if score == 7:
                    assert c.get("/modules/2/1").status_code == 403
        assert c.get("/theory").status_code == 200
        for marks in [2, 3]:
            url = c.post("/theory").location
            assert url.startswith("/theory/")
            assert "One point each" not in c.get(url).text
            assert self.login(2).get(url).status_code == 404
            data = dict(action="automatic", revision=0, q111="Private", q112="Test")
            assert c.post(url, data=data).json["revision"] == 1
            assert c.post(url, data=data).status_code == 409
            data.update(action="submit", revision=1, confirm="yes")
            assert c.post(url, data=data).status_code == 303
            assert c.post(url, data=data).status_code == 409
            assert c.get(url).status_code == 200
            mark = url.replace("/theory", "/mark")
            assert self.login(3).get(mark).status_code == 403
            assert o.get(mark).status_code == 200
            d = dict(action="release", revision=2, feedback="Good", notes="Secret")
            assert o.post(mark, data=d).status_code == 400
            d.update(m112=marks, action="save")
            assert o.post(mark, data=d).status_code == 303
            assert "Good" not in c.get(url).text
            assert o.post(mark, data=d).status_code == 409
            d.update(revision=3, action="release")
            assert o.post(mark, data=d).status_code == 303
            assert "Secret" not in c.get(url).text
            assert ("Passed" if marks == 3 else "Failed") in c.get(url).text
        assert o.get("/staff/2").status_code == 200
        assert (
            o.post(
                "/staff/2",
                data=dict(
                    action="practical",
                    reference=url.split("/")[-1],
                    previous=0,
                    scenario="Demo",
                    strengths="Good",
                    improvements="Communication",
                    plan="Review",
                    score=88,
                    outcome="Pass",
                ),
            ).status_code
            == 303
        )
        assert "Course complete" in c.get("/dashboard").text
        assert c.get("/modules/11/1").status_code == 200
        assert c.post("/theory").status_code == 403
        with self.app.app_context():
            assert Assessment.query.count() == 2 and QuizAttempt.query.count() == 12

    def test_csrf(self):
        self.app.config["WTF_CSRF_ENABLED"] = True
        assert self.c.post("/logout").status_code == 400
        assert self.c.get("/logout").status_code == 405

    def test_thresholds(self):
        with self.app.app_context():
            user = db.session.get(User, 2)
            owner = db.session.get(User, 1)
            q = Question.query.filter_by(kind="scenario").one()
            for score, expected in [(79, "failed"), (80, "passed")]:
                e = Assessment(user=user, status="submitted", pass_mark=80)
                e.answers.append(
                    AssessmentAnswer(
                        question=q,
                        prompt_snapshot="Fixture",
                        marks=score,
                        max_marks=100,
                    )
                )
                db.session.add(e)
                e.release(owner, "Test")
                assert e.status == expected
                db.session.commit()

    def test_invite_race(self):
        from concurrent.futures import ThreadPoolExecutor
        from database.models import ActivationToken

        with self.app.app_context():
            u = User(username="Pending")
            db.session.add(u)
            token = ActivationToken.issue(u)
            db.session.commit()

        def redeem(i):
            return (
                self.app.test_client()
                .post(
                    "/activate",
                    data=dict(password=self.pw, confirm=self.pw, code=token),
                )
                .status_code
            )

        with ThreadPoolExecutor(2) as pool:
            assert sorted(pool.map(redeem, [1, 2])) == [303, 400]
