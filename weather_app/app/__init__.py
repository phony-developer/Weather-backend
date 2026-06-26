from flask import Flask
from flask_cors import CORS
from app.database import init_db
from app.routes.weather import weather_bp
from app.routes.records import records_bp
from app.routes.export import export_bp


def create_app():
    app = Flask(__name__)
    CORS(app)

    app.config.from_object("app.config.Config")

    init_db(app)

    app.register_blueprint(weather_bp, url_prefix="/api/weather")
    app.register_blueprint(records_bp, url_prefix="/api/records")
    app.register_blueprint(export_bp, url_prefix="/api/export")

    @app.route("/")
    def index():
        return {
            "app": "PM Accelerator Weather App",
            "author": "Your Name",
            "description": (
                "Product Manager Accelerator is a global community empowering "
                "aspiring and existing product managers with the skills, network, "
                "and opportunities to accelerate their PM careers through mentorship, "
                "real-world projects, and industry connections."
            ),
            "version": "1.0.0",
            "endpoints": {
                "weather": "/api/weather",
                "records": "/api/records",
                "export": "/api/export",
            },
        }

    return app
