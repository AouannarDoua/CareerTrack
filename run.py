"""Entry point: ``python run.py`` starts CareerTrack on http://127.0.0.1:5000."""
import os

from app import create_app

app = create_app(os.environ.get("FLASK_CONFIG", "development"))

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=app.config.get("DEBUG", False))
