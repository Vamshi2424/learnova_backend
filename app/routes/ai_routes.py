from flask import Blueprint, jsonify, request
from ..auth import get_current_user, roles_required
from ..models import Course
from ..services.ai_service import AIServiceError, answer_question, generate_practice, get_ai_status

bp = Blueprint('ai', __name__)


def _build_course_context(course_id, extra_context=''):
    parts = []
    if course_id:
        try:
            course = Course.query.get(int(course_id))
        except (TypeError, ValueError):
            course = None
        if course:
            lessons = ', '.join(lesson.title for lesson in course.lessons[:12])
            parts.append(
                f'Course: {course.title} ({course.category}, {course.level})\n'
                f'Description: {course.description}\n'
                f'Lessons: {lessons or "N/A"}'
            )
    if extra_context and str(extra_context).strip():
        parts.append(str(extra_context).strip())
    return '\n\n'.join(parts)


@bp.get('/ai/status')
@roles_required('student', 'teacher', 'admin')
def ai_status():
    return jsonify(get_ai_status())


@bp.post('/ai/ask')
@roles_required('student', 'teacher', 'admin')
def ask_ai():
    data = request.get_json(silent=True) or {}
    message = (data.get('message') or '').strip()
    if not message:
        return jsonify({'error': 'Please enter a question'}), 400
    user = get_current_user()
    context = _build_course_context(data.get('course_id'), data.get('context', ''))
    try:
        result = answer_question(
            message,
            context=context,
            history=data.get('history'),
            model=data.get('model'),
            user_role=user.role if user else 'student',
        )
        return jsonify(result)
    except AIServiceError as exc:
        return jsonify({'error': str(exc)}), 502


@bp.post('/ai/practice')
@roles_required('student', 'teacher', 'admin')
def practice_ai():
    data = request.get_json(silent=True) or {}
    topic = (data.get('topic') or '').strip()
    if not topic:
        return jsonify({'error': 'A topic is required'}), 400
    context = _build_course_context(data.get('course_id'), data.get('context', ''))
    try:
        result = generate_practice(
            topic,
            difficulty=data.get('difficulty', 'medium'),
            count=data.get('count', 3),
            context=context,
            model=data.get('model'),
        )
        return jsonify(result)
    except AIServiceError as exc:
        return jsonify({'error': str(exc)}), 502
