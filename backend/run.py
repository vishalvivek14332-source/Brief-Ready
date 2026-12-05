from app import create_app
from config.settings import settings

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=settings.PORT, debug=settings.FLASK_ENV == "development")
