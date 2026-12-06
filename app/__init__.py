from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from config import Config
from .extensions import db, jwt, revoked_tokens

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    CORS(app, resources={r'/api/*': {'origins': app.config['CORS_ORIGINS']}})
    db.init_app(app)
    jwt.init_app(app)

    @jwt.token_in_blocklist_loader
    def is_token_revoked(_jwt_header, jwt_payload):
        return jwt_payload.get('jti') in revoked_tokens

    @app.get('/')
    def index():
        return jsonify({'name': 'Student LMS API', 'status': 'online', 'version': '1.0.0'})

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({'error': 'Resource not found'}), 404

    @app.errorhandler(500)
    def server_error(_error):
        db.session.rollback()
        return jsonify({'error': 'Unexpected server error'}), 500

    with app.app_context():
        from .models import User, Student, Teacher, Course, Enrollment, Lesson, LessonCompletion, StudyMaterial, Quiz, QuizQuestion, QuizAttempt, Assignment, Submission, Result, Attendance, Notification, Announcement
        db.create_all()

    from .routes.api import api
    app.register_blueprint(api, url_prefix='/api')
    return app
