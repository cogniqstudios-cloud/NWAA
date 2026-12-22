from flask import Blueprint, render_template

public = Blueprint("public", __name__)


@public.get("/")
def index():
    return render_template("index.html")


def register_blueprints(app):
    from .auth import auth
    from .training import training
    from .dashboard import dashboard
    from .assessments import assessments
    from .instructor import instructor
    from .sim import sim

    for bp in (public, auth, dashboard, training, assessments, instructor, sim):
        app.register_blueprint(bp)
