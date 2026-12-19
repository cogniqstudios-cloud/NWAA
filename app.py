
from flask import Flask, render_template

# Initialise Flask application
app = Flask(__name__)

# Application configuration
app.config["SECRET_KEY"] = "CHANGE-THIS-TO-A-SECRET-KEY"

# Website homepage
@app.route("/")
def home():
    return render_template("index.html")


# Application health check
@app.route("/health")
def health():
    return {
        "status": "online",
        "application": "NWAA Training",
        "version": "1.0.0"
    }


# Run application locally
if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
