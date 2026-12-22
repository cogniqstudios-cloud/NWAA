"""
NWAA Training Academy
NORTHWEST Merseyside RP

Central blueprint registration and public routes.
"""

from flask import Blueprint, Flask, render_template_string


# =========================================================
# PUBLIC BLUEPRINT
# =========================================================

public = Blueprint(
    "public",
    __name__
)


# =========================================================
# TEMPORARY PUBLIC HOMEPAGE
# =========================================================

@public.get("/")
def index():
    """
    Display the temporary academy homepage.

    This will be replaced with templates/index.html
    once the public website templates are complete.
    """

    return render_template_string(
        """
        <!DOCTYPE html>
        <html lang="en-GB">

        <head>

            <meta charset="UTF-8">

            <meta
                name="viewport"
                content="width=device-width, initial-scale=1.0"
            >

            <title>NWAA Training Academy</title>

            <style>

                :root {
                    --background: #091321;
                    --panel: #101F33;
                    --border: #243750;
                    --primary: #FFCF3F;
                    --brand: #ED404C;
                    --text: #FFFFFF;
                    --secondary: #A9BBD1;
                }

                * {
                    box-sizing: border-box;
                    margin: 0;
                    padding: 0;
                }

                body {
                    background: var(--background);
                    color: var(--text);
                    font-family: Arial, Helvetica, sans-serif;
                    min-height: 100vh;
                    display: flex;
                    flex-direction: column;
                    line-height: 1.6;
                }

                header {
                    background: var(--panel);
                    border-bottom: 1px solid var(--border);
                    padding: 24px 6%;
                    display: flex;
                    align-items: center;
                    justify-content: space-between;
                    gap: 20px;
                    flex-wrap: wrap;
                }

                .brand {
                    display: flex;
                    align-items: center;
                    gap: 14px;
                }

                .brand-mark {
                    background: var(--brand);
                    color: white;
                    width: 48px;
                    height: 48px;
                    border-radius: 10px;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    font-size: 30px;
                    font-weight: bold;
                }

                .brand-title {
                    font-size: 20px;
                    font-weight: 700;
                    letter-spacing: 1px;
                }

                .brand-subtitle {
                    color: var(--secondary);
                    font-size: 12px;
                    letter-spacing: 1px;
                }

                .status {
                    color: var(--primary);
                    background: rgba(255, 207, 63, 0.08);
                    border: 1px solid rgba(255, 207, 63, 0.25);
                    padding: 8px 16px;
                    border-radius: 8px;
                    font-size: 13px;
                    font-weight: 600;
                }

                main {
                    width: 100%;
                    max-width: 1200px;
                    margin: auto;
                    padding: 80px 6%;
                }

                .category {
                    color: var(--primary);
                    font-size: 13px;
                    font-weight: bold;
                    letter-spacing: 3px;
                    text-transform: uppercase;
                    margin-bottom: 18px;
                }

                h1 {
                    font-size: clamp(36px, 6vw, 68px);
                    line-height: 1.15;
                    margin-bottom: 24px;
                }

                .highlight {
                    color: var(--primary);
                }

                .description {
                    color: var(--secondary);
                    max-width: 700px;
                    font-size: 18px;
                    margin-bottom: 40px;
                }

                .cards {
                    display: grid;
                    grid-template-columns: repeat(
                        auto-fit,
                        minmax(min(240px, 100%), 1fr)
                    );
                    gap: 20px;
                    margin-bottom: 40px;
                }

                .card {
                    background: var(--panel);
                    border: 1px solid var(--border);
                    border-radius: 14px;
                    padding: 26px;
                }

                .card-number {
                    color: var(--primary);
                    font-size: 14px;
                    font-weight: bold;
                    margin-bottom: 14px;
                }

                .card h2 {
                    font-size: 19px;
                    margin-bottom: 10px;
                }

                .card p {
                    color: var(--secondary);
                    font-size: 14px;
                }

                .access-panel {
                    padding: 26px;
                    background: var(--panel);
                    border: 1px solid var(--border);
                    border-left: 4px solid var(--primary);
                    border-radius: 12px;
                    margin-bottom: 24px;
                }

                .access-panel h2 {
                    font-size: 19px;
                    margin-bottom: 8px;
                }

                .access-panel p {
                    color: var(--secondary);
                    font-size: 15px;
                }

                .disclaimer {
                    background: rgba(237, 64, 76, 0.06);
                    border: 1px solid rgba(237, 64, 76, 0.25);
                    border-radius: 12px;
                    padding: 24px;
                }

                .disclaimer h2 {
                    color: #FF8490;
                    font-size: 16px;
                    margin-bottom: 8px;
                }

                .disclaimer p {
                    color: var(--secondary);
                    font-size: 14px;
                }

                footer {
                    border-top: 1px solid var(--border);
                    color: var(--secondary);
                    padding: 22px 6%;
                    text-align: center;
                    font-size: 13px;
                }

                @media (max-width: 600px) {

                    header {
                        padding: 18px 5%;
                    }

                    main {
                        padding: 45px 5%;
                    }

                    .brand-title {
                        font-size: 17px;
                    }

                    .description {
                        font-size: 16px;
                    }

                    .card {
                        padding: 20px;
                    }

                }

            </style>

        </head>

        <body>

            <header>

                <div class="brand">

                    <div class="brand-mark" aria-hidden="true">
                        +
                    </div>

                    <div>

                        <div class="brand-title">
                            NWAA TRAINING
                        </div>

                        <div class="brand-subtitle">
                            HEMS TRAINING ACADEMY
                        </div>

                    </div>

                </div>

                <div class="status">
                    Platform in development
                </div>

            </header>

            <main>

                <div class="category">
                    NORTHWEST MERSEYSIDE RP
                </div>

                <h1>
                    HEMS Doctor
                    <br>
                    <span class="highlight">
                        Training Academy
                    </span>
                </h1>

                <p class="description">
                    A dedicated training and assessment platform
                    for aspiring Helicopter Emergency Medical
                    Service Doctors within NORTHWEST Merseyside RP.
                </p>

                <section
                    class="cards"
                    aria-label="Training stages"
                >

                    <article class="card">

                        <div class="card-number">
                            STAGE 01
                        </div>

                        <h2>Training Modules</h2>

                        <p>
                            Complete eleven structured training
                            modules covering the fictional HEMS
                            Doctor roleplay curriculum.
                        </p>

                    </article>

                    <article class="card">

                        <div class="card-number">
                            STAGE 02
                        </div>

                        <h2>Theory Assessment</h2>

                        <p>
                            Demonstrate your understanding through
                            objective questions and written
                            scenario-based assessments.
                        </p>

                    </article>

                    <article class="card">

                        <div class="card-number">
                            STAGE 03
                        </div>

                        <h2>Practical Assessment</h2>

                        <p>
                            Apply your knowledge during supervised
                            fictional roleplay scenarios assessed
                            by an authorised instructor.
                        </p>

                    </article>

                </section>

                <section class="access-panel">

                    <h2>Academy Access</h2>

                    <p>
                        Access to the Training Academy is restricted
                        to approved applicants. Account activation
                        and sign-in are currently unavailable while
                        the platform is being developed.
                    </p>

                </section>

                <aside class="disclaimer">

                    <h2>Roleplay Disclaimer</h2>

                    <p>
                        NWAA Training Academy is an independent
                        roleplay project for NORTHWEST Merseyside RP.
                        It is not affiliated with the NHS, any
                        ambulance service or air ambulance charity.
                        Training is fictional, provides no real-world
                        clinical qualification and must not be used
                        to guide patient care.
                    </p>

                </aside>

            </main>

            <footer>

                NWAA Training Academy
                &nbsp; | &nbsp;
                NORTHWEST Merseyside RP
                &nbsp; | &nbsp;
                Roleplay Only

            </footer>

        </body>

        </html>
        """
    )


# =========================================================
# BLUEPRINT REGISTRATION
# =========================================================

def register_blueprints(app: Flask) -> None:

    """
    Register all implemented website blueprints.
    """

    from .auth import auth

    # Public website

    app.register_blueprint(public)

    # Authentication and account activation

    app.register_blueprint(auth)
