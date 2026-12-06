import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import create_app  # noqa: E402
from config.settings import settings  # noqa: E402

app = create_app()

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=settings.PORT,
        debug=settings.FLASK_ENV == "development",
    )
