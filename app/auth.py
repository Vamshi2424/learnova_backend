from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt, get_jwt_identity, verify_jwt_in_request
from .models import User


def get_current_user():
    try:
        user_id = int(get_jwt_identity())
    except (TypeError, ValueError, RuntimeError):
        # Public endpoints may call this helper without a JWT.
        return None
    return User.query.get(user_id)


def roles_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            user = get_current_user()
            if not user or user.status != 'active':
                return jsonify({'error': 'Active user account required'}), 403
            if roles and user.role not in roles:
                return jsonify({'error': 'You do not have permission for this action'}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def auth_required(fn):
    return roles_required('student', 'teacher', 'admin')(fn)
