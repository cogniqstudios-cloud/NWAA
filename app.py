
from flask import Flask, render_template

from config import Config
from database.database import initialise_database


# Initialise Flask application
app = Flask(__name__)

# Load website configuration
app.config.from_object(Config)


# Initialise the database
initialise_database(app.config["DATABASE_PATH"])


# Website homepage
@app.route("/")
def home():
    return render_template("index.html")


# Application health check
@app.route("/health")
def health():
    return {
        "status": "online",
        "application": app.config["SITE_NAME"],
        "version": app.config["SITE_VERSION"]
    }


# Run application locally
if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
