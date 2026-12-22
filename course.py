"""Private course import and isolated practice fixtures."""

import json, re, click
from pathlib import Path
from flask import current_app
from PIL import Image, ImageDraw
from database import db
from database.models import (
    Module,
    Slide,
    Question,
    ModuleProgress,
    QuizAttempt,
    Assessment,
    User,
    revoke,
    AuditLog,
)


def require(ok, msg):
    if not ok:
        raise click.ClickException(msg)


def import_bank(data):
    folder = Path(current_app.instance_path) / "slides"
    seen = set()
    for entry in data["modules"]:
        m = Module.query.filter_by(number=entry["number"]).first()
        require(
            m and m.id not in seen and entry["slides"],
            "Check module numbers and slides.",
        )
        seen.add(m.id)
        questions = entry["questions"]
        require(len(questions) == 10, "Supply exactly ten questions per module.")
        ids = [s["id"] for s in entry["slides"]]
        require(len(set(ids)) == len(ids), "Duplicate slide ID.")
        if ModuleProgress.query.filter_by(module_id=m.id).first():
            require(
                ids == [s.google_slide_id for s in m.slides],
                "Cannot reorder a course in use.",
            )
        for i, s in enumerate(entry["slides"], 1):
            sid = s["id"]
            require(re.fullmatch("[A-Za-z0-9_-]+", sid), "Invalid slide ID.")
            path = folder / (sid + ".png")
            require(path.is_file(), f"Missing slide {sid}.")
            with Image.open(path) as im:
                require(im.format == "PNG", "Use PNG slides.")
                im.verify()
            row = Slide.query.filter_by(module_id=m.id, position=i).first() or Slide(
                module_id=m.id, position=i
            )
            row.google_slide_id = sid
            row.title = s["title"]
            db.session.add(row)
        Slide.query.filter(Slide.module_id == m.id, Slide.position > len(ids)).delete()
        set_questions(m.id, questions)
        m.published = entry.get("published") is True
    if data.get("theory"):
        require(
            {q["kind"] for q in data["theory"]} == {"objective", "scenario"},
            "Use both question types.",
        )
        set_questions(None, data["theory"])
    db.session.commit()


def set_questions(mid, questions):
    old = (
        Question.query.filter_by(module_id=mid, enabled=True)
        .order_by(Question.id)
        .all()
    )
    rows = []
    for q in questions:
        scenario = q["kind"] == "scenario"
        choices = q.get("choices", [])
        key = q.get("rubric" if scenario else "answer", "")
        marks = q.get("marks", 1)
        require(
            q["prompt"].strip()
            and isinstance(key, str)
            and key.strip()
            and type(marks) == int
            and marks > 0,
            "Invalid question.",
        )
        if scenario:
            require(mid is None, "Scenarios belong in final theory.")
        else:
            require(
                q["kind"] == "objective"
                and marks == 1
                and isinstance(choices, list)
                and all(isinstance(c, str) and c.strip() for c in choices)
                and len(set(choices)) == len(choices) >= 2
                and key in choices,
                "Invalid options or answer.",
            )
        rows.append(
            dict(
                kind=q["kind"],
                prompt=q["prompt"],
                choices=choices,
                correct_answer=key,
                max_marks=marks,
            )
        )
    if len(old) == len(rows) and all(
        all(getattr(o, k) == v for k, v in r.items()) for o, r in zip(old, rows)
    ):
        return
    for o in old:
        o.enabled = False
    for r in rows:
        db.session.add(Question(module_id=mid, **r))


def demo():
    require(
        current_app.config["MODE"] != "production"
        and not Question.query.first()
        and not Slide.query.first()
        and not User.query.first(),
        "Use a new empty development database after init-db and before creating accounts.",
    )
    folder = Path(current_app.instance_path) / "slides"
    folder.mkdir(exist_ok=True)
    (folder.parent / ".demo").touch()
    data = {"modules": [], "theory": []}
    for m in Module.query.all():
        slides = []
        for i in (1, 2):
            sid = f"demo_{m.number}_{i}"
            title = (
                "Use fictional details only" if i == 1 else "Keep setup links private"
            )
            im = Image.new("RGB", (960, 500), "#102940")
            d = ImageDraw.Draw(im)
            d.text(
                (50, 60),
                f"NWAA    /    DEMO    /    {m.number:02d}",
                fill="#ffcf3f",
                font_size=25,
            )
            d.text((50, 165), title, fill="white", font_size=42)
            d.text(
                (50, 300),
                "Interface test only. This is not course material.",
                font_size=23,
            )
            im.save(folder / (sid + ".png"))
            slides.append(dict(id=sid, title=title))
        questions = [
            dict(
                kind="objective",
                prompt=f"Demo {i+1}. Select the word Private.",
                choices=["Public", "Private"],
                answer="Private",
            )
            for i in range(10)
        ]
        data["modules"].append(
            dict(number=m.number, slides=slides, questions=questions, published=True)
        )
    data["theory"] = [
        questions[0],
        dict(
            kind="scenario",
            prompt="Demo only. Explain how to keep fictional case notes private.",
            marks=4,
            rubric="One point each for fictional details, limited access, private storage and removal when no longer needed.",
        ),
    ]
    import_bank(data)


def install(app):
    @app.cli.command("import-course")
    @click.argument("file", type=click.Path(exists=True, path_type=Path))
    def load(file):
        try:
            import_bank(json.loads(file.read_text(encoding="utf-8-sig")))
        except (ValueError, KeyError, TypeError, OSError, AttributeError) as e:
            raise click.ClickException("Check JSON and slide files.") from e
        click.echo("Course imported.")

    @app.cli.command("demo-course")
    def fixtures():
        demo()
        click.echo("Synthetic course loaded. Keep this instance separate.")

    @app.cli.command("reset-password")
    @click.argument("username")
    def reset(username):
        u = User.query.filter_by(username=username, status="active").first()
        require(u, "No active user.")
        pwd = click.prompt(
            "New private password", hide_input=True, confirmation_prompt=True
        )
        require(len(pwd) >= 12, "Minimum 12 characters.")
        u.set_password(pwd)
        revoke(u.id)
        db.session.add(AuditLog(action="Local password reset", target=u.username))
        db.session.commit()
