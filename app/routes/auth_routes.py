from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt, get_jwt_identity, jwt_required
from ..auth import get_current_user, roles_required
from ..extensions import db, revoked_tokens
from ..models import User, Student, Teacher

bp = Blueprint('auth', __name__)


def valid_email(value):
    return isinstance(value, str) and '@' in value and '.' in value.split('@')[-1]


@bp.post('/auth/register')
def register():
    data = request.get_json(silent=True) or {}
    name, email, password = (data.get('name') or '').strip(), (data.get('email') or '').strip().lower(), data.get('password') or ''
    role = data.get('role', 'student')
    if not name or not valid_email(email) or len(password) < 6:
        return jsonify({'error': 'Name, a valid email, and a password of at least 6 characters are required'}), 400
    if role not in ('student', 'teacher'):
        role = 'student'
    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'An account with this email already exists'}), 409
    user = User(name=name, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()
    if role == 'student':
        db.session.add(Student(user_id=user.id, major=data.get('major', 'Computer Science'), semester=data.get('semester', 'Semester 1')))
    else:
        db.session.add(Teacher(user_id=user.id, specialization=data.get('specialization', 'Technology & Innovation')))
    db.session.commit()
    token = create_access_token(identity=str(user.id), additional_claims={'role': user.role})
    return jsonify({'message': 'Account created successfully', 'token': token, 'user': user.to_dict()}), 201


@bp.post('/auth/login')
def login():
    data = request.get_json(silent=True) or {}
    email, password = (data.get('email') or '').strip().lower(), data.get('password') or ''
    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({'error': 'Invalid email or password'}), 401
    if user.status != 'active':
        return jsonify({'error': 'This account is not active'}), 403
    token = create_access_token(identity=str(user.id), additional_claims={'role': user.role})
    return jsonify({'token': token, 'user': user.to_dict()})


@bp.post('/auth/logout')
@jwt_required()
def logout():
    revoked_tokens.add(get_jwt().get('jti'))
    return jsonify({'message': 'Logged out successfully'})


@bp.get('/auth/me')
@jwt_required()
def me():
    user = get_current_user()
    return jsonify({'user': user.to_dict() if user else None}) if user else (jsonify({'error': 'User not found'}), 404)


@bp.get('/users')
@roles_required('admin')
def users():
    return jsonify({'users': [u.to_dict() for u in User.query.order_by(User.created_at.desc()).all()]})


@bp.patch('/users/<int:user_id>/status')
@roles_required('admin')
def update_user_status(user_id):
    user = User.query.get_or_404(user_id)
    status = (request.get_json(silent=True) or {}).get('status', 'active')
    if status not in ('active', 'suspended'):
        return jsonify({'error': 'Invalid status'}), 400
    user.status = status
    db.session.commit()
    return jsonify({'user': user.to_dict()})
