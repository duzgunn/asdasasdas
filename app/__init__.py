"""Main application package."""
from flask import Flask
from flasgger import Swagger

from .config import config_by_name
from .extensions import db, migrate, celery, jwt


def create_app(config_name: str) -> Flask:
    """Application factory function."""
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    # Mandatory config validation for critical secrets/URIs
    mandatory_keys = ["JWT_SECRET_KEY", "SQLALCHEMY_DATABASE_URI"]
    missing = [k for k in mandatory_keys if not app.config.get(k)]
    if missing:
        raise RuntimeError(f"Missing mandatory configuration keys: {', '.join(missing)}")

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    celery.conf.update(app.config)

    # Initialize Swagger
    swagger_template = {
        "swagger": "2.0",
        "info": {
            "title": "DCIM Backend API",
            "description": "API documentation for the DCIM Backend application",
            "version": "1.0.0"
        },
        "securityDefinitions": {
            "bearerAuth": {
                "type": "apiKey",
                "name": "Authorization",
                "in": "header",
                "description": '''JWT Authorization header using the Bearer scheme. Example: "Authorization: Bearer {token}" '''
            }
        },
        "security": [
            {
                "bearerAuth": []
            }
        ]
    }

    swagger_config = {
        "headers": [],
        "specs": [
            {
                "endpoint": 'apispec_1',
                "route": '/apispec_1.json',
                "rule_filter": lambda rule: True,  # all in
                "model_filter": lambda tag: True,  # all in
            }
        ],
        "static_url_path": "/flasgger_static",
        "swagger_ui_bundle_js": "/flasgger_static/swagger-ui-bundle.js",
        "swagger_ui_standalone_preset_js": "/flasgger_static/swagger-ui-standalone-preset.js",
        "swagger_ui_css": "/flasgger_static/swagger-ui.css",
        "swagger_ui_favicon_url": "/flasgger_static/favicon-32x32.png",
        "doc_dir": "./app/routes" # This is for API definitions, not UI assets
    }
    Swagger(app, config=swagger_config, template=swagger_template)

    # Callback for checking if a token is blacklisted
    @jwt.token_in_blocklist_loader
    def check_if_token_in_blocklist(jwt_header, jwt_payload):
        from .services.auth_service import AuthService
        jti = jwt_payload["jti"]
        return AuthService.is_token_blacklisted(jti)

    with app.app_context():
        # Import models
        from .models import user, server, token_blacklist, template

        # Import and register Blueprints
        from .routes.auth import auth_bp
        from .routes.user import user_bp
        from .routes.server import server_bp
        from .routes.metric import metric_bp
        from .routes.template import template_bp
        from .routes.alert import alert_bp
        from .routes.rbac import rbac_bp
        app.register_blueprint(auth_bp, url_prefix='/api/auth')
        app.register_blueprint(user_bp, url_prefix='/api/users')
        app.register_blueprint(server_bp, url_prefix='/api/servers')
        app.register_blueprint(metric_bp, url_prefix='/api')
        app.register_blueprint(template_bp, url_prefix='/api/templates')
        app.register_blueprint(alert_bp) # The url_prefix is already defined in the blueprint
        app.register_blueprint(rbac_bp)  # url_prefix is already defined in the blueprint

    return app