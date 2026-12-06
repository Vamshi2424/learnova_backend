from flask import Blueprint
from .auth_routes import bp as auth_bp
from .learning_routes import bp as learning_bp
from .assessment_routes import bp as assessment_bp
from .admin_routes import bp as admin_bp
from .ai_routes import bp as ai_bp

api = Blueprint('api', __name__)
api.register_blueprint(auth_bp)
api.register_blueprint(learning_bp)
api.register_blueprint(assessment_bp)
api.register_blueprint(admin_bp)
api.register_blueprint(ai_bp)
