from datetime import date, datetime, timedelta
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity
from ..auth import auth_required, get_current_user, roles_required
from ..extensions import db
from ..models import User, Student, Teacher, Course, Enrollment, Lesson, LessonCompletion, StudyMaterial, Attendance, Notification, Announcement
from ..utils.serializers import course_dict, lesson_dict, material_dict, notification_dict, result_dict

bp = Blueprint('learning', __name__)


def current_student():
    user = get_current_user()
    return user.student_profile if user and user.student_profile else None


def notify(user_id, title, message, notification_type='info'):
    db.session.add(Notification(user_id=user_id, title=title, message=message, notification_type=notification_type))


@bp.get('/courses')
def list_courses():
    query = Course.query.filter(Course.status.in_(['published', 'approved']))
    search = (request.args.get('search') or '').strip()
    category, level = request.args.get('category'), request.args.get('level')
    if search:
        query = query.filter(db.or_(Course.title.ilike(f'%{search}%'), Course.description.ilike(f'%{search}%')))
    if category and category != 'All': query = query.filter_by(category=category)
    if level and level != 'All': query = query.filter_by(level=level)
    student = current_student()
    return jsonify({'courses': [course_dict(c, student.id if student else None) for c in query.order_by(Course.created_at.desc()).all()]})


@bp.get('/courses/<int:course_id>')
@auth_required
def get_course(course_id):
    course = Course.query.get_or_404(course_id)
    user = get_current_user()
    if user.role == 'student' and course.status not in ('published', 'approved'):
        return jsonify({'error': 'This course is not available to students'}), 404
    student = current_student()
    return jsonify({'course': course_dict(course, student.id if student else None, detailed=True)})


@bp.post('/courses')
@roles_required('teacher', 'admin')
def create_course():
    data = request.get_json(silent=True) or {}
    user = get_current_user()
    teacher = user.teacher_profile if user.role == 'teacher' else Teacher.query.first()
    if not teacher:
        return jsonify({'error': 'A teacher profile is required'}), 400
    title, description = (data.get('title') or '').strip(), (data.get('description') or '').strip()
    if not title or not description: return jsonify({'error': 'Title and description are required'}), 400
    slug = '-'.join(title.lower().split())
    if Course.query.filter_by(slug=slug).first(): slug = f'{slug}-{int(datetime.utcnow().timestamp())}'
    course = Course(title=title, slug=slug, description=description, category=data.get('category', 'Development'), level=data.get('level', 'Beginner'), image_url=data.get('image_url') or None, duration=data.get('duration', '6 weeks'), status='pending' if user.role == 'teacher' else 'published', teacher_id=teacher.id)
    db.session.add(course); db.session.commit()
    return jsonify({'course': course_dict(course)}), 201


@bp.put('/courses/<int:course_id>')
@roles_required('teacher', 'admin')
def update_course(course_id):
    course = Course.query.get_or_404(course_id); user = get_current_user()
    if user.role == 'teacher' and course.teacher.user_id != user.id: return jsonify({'error': 'You do not own this course'}), 403
    data = request.get_json(silent=True) or {}
    for key in ('title', 'description', 'category', 'level', 'image_url', 'duration'):
        if key in data: setattr(course, key, data[key])
    if user.role == 'admin' and data.get('status') in ('published', 'approved', 'pending', 'archived'): course.status = data['status']
    db.session.commit(); return jsonify({'course': course_dict(course)})


@bp.delete('/courses/<int:course_id>')
@roles_required('teacher', 'admin')
def delete_course(course_id):
    course = Course.query.get_or_404(course_id); user = get_current_user()
    if user.role == 'teacher' and course.teacher.user_id != user.id: return jsonify({'error': 'You do not own this course'}), 403
    course.status = 'archived'; db.session.commit(); return jsonify({'message': 'Course archived'})


@bp.post('/courses/<int:course_id>/enroll')
@roles_required('student')
def enroll(course_id):
    course = Course.query.get_or_404(course_id); student = current_student()
    if course.status not in ('published', 'approved'):
        return jsonify({'error': 'This course is not open for enrollment'}), 400
    if not student: return jsonify({'error': 'Student profile not found'}), 400
    if Enrollment.query.filter_by(course_id=course.id, student_id=student.id).first(): return jsonify({'error': 'You are already enrolled'}), 409
    db.session.add(Enrollment(course_id=course.id, student_id=student.id))
    notify(student.user_id, 'Welcome to your new course', f'You are now enrolled in {course.title}.', 'course')
    db.session.commit(); return jsonify({'message': 'Enrolled successfully', 'course': course_dict(course, student.id)})


@bp.get('/student/courses')
@roles_required('student')
def student_courses():
    student = current_student(); items = Enrollment.query.filter_by(student_id=student.id).order_by(Enrollment.enrolled_at.desc()).all()
    return jsonify({'courses': [course_dict(x.course, student.id) for x in items]})


@bp.get('/courses/<int:course_id>/lessons')
@auth_required
def course_lessons(course_id):
    course = Course.query.get_or_404(course_id); user = get_current_user()
    if user.role == 'student' and course.status not in ('published', 'approved'):
        return jsonify({'error': 'This course is not available to students'}), 404
    student = current_student()
    return jsonify({'lessons': [lesson_dict(x, student.id if student else None) for x in course.lessons]})


@bp.post('/lessons')
@roles_required('teacher', 'admin')
def add_lesson():
    data = request.get_json(silent=True) or {}; course = Course.query.get_or_404(data.get('course_id')); user = get_current_user()
    if user.role == 'teacher' and course.teacher.user_id != user.id: return jsonify({'error': 'You do not own this course'}), 403
    lesson = Lesson(course_id=course.id, title=data.get('title', 'New lesson'), description=data.get('description', ''), video_url=data.get('video_url', ''), duration_minutes=int(data.get('duration_minutes', 20)), order_index=int(data.get('order_index', len(course.lessons) + 1)), is_preview=bool(data.get('is_preview', False)))
    db.session.add(lesson); db.session.commit(); return jsonify({'lesson': lesson_dict(lesson)}), 201


@bp.post('/lessons/<int:lesson_id>/complete')
@roles_required('student')
def complete_lesson(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id); student = current_student()
    if not Enrollment.query.filter_by(student_id=student.id, course_id=lesson.course_id).first(): return jsonify({'error': 'Enroll in the course first'}), 403
    if not LessonCompletion.query.filter_by(student_id=student.id, lesson_id=lesson.id).first(): db.session.add(LessonCompletion(student_id=student.id, lesson_id=lesson.id))
    db.session.commit(); return jsonify({'lesson': lesson_dict(lesson, student.id), 'message': 'Lesson marked complete'})


@bp.post('/materials')
@roles_required('teacher', 'admin')
def add_material():
    data = request.get_json(silent=True) or {}; course = Course.query.get_or_404(data.get('course_id')); user = get_current_user()
    if user.role == 'teacher' and course.teacher.user_id != user.id: return jsonify({'error': 'You do not own this course'}), 403
    item = StudyMaterial(course_id=course.id, title=data.get('title', 'Study material'), file_url=data.get('file_url', '#'), material_type=data.get('material_type', 'PDF'))
    db.session.add(item); db.session.commit(); return jsonify({'material': material_dict(item)}), 201


@bp.get('/student/dashboard')
@roles_required('student')
def student_dashboard():
    student = current_student(); enrollments = Enrollment.query.filter_by(student_id=student.id).all(); courses = [x.course for x in enrollments]
    completions = LessonCompletion.query.filter_by(student_id=student.id).all(); completion_ids = {x.lesson_id for x in completions}
    total_lessons = sum(len(c.lessons) for c in courses); completed_lessons = sum(1 for c in courses for l in c.lessons if l.id in completion_ids)
    from ..models import Assignment, Submission, QuizAttempt
    assignments = Assignment.query.filter(Assignment.course_id.in_([c.id for c in courses])).all() if courses else []
    pending = sum(1 for a in assignments if not any(s.student_id == student.id for s in a.submissions))
    attempts = QuizAttempt.query.filter_by(student_id=student.id).all()
    average = round(sum(x.percentage for x in attempts) / len(attempts), 1) if attempts else 0
    attendance = Attendance.query.filter_by(student_id=student.id).all(); attendance_pct = round(sum(x.status == 'Present' for x in attendance) / len(attendance) * 100) if attendance else 94
    return jsonify({'summary': {'total_courses': len(courses), 'enrolled_courses': len(courses), 'completed_courses': sum(1 for c in courses if c.lessons and all(l.id in completion_ids for l in c.lessons)), 'pending_assignments': pending, 'upcoming_quizzes': sum(len(c.quizzes) for c in courses), 'average_score': average, 'attendance_percentage': attendance_pct, 'course_progress': round(completed_lessons / total_lessons * 100) if total_lessons else 0}, 'courses': [course_dict(c, student.id) for c in courses[:4]], 'recent_activity': []})


@bp.get('/student/progress')
@roles_required('student')
def student_progress():
    student = current_student(); enrollments = Enrollment.query.filter_by(student_id=student.id).all()
    return jsonify({'progress': [course_dict(x.course, student.id) for x in enrollments]})


@bp.get('/student/attendance')
@roles_required('student')
def student_attendance():
    student = current_student(); items = Attendance.query.filter_by(student_id=student.id).order_by(Attendance.date.desc()).all()
    return jsonify({'attendance': [{'id': x.id, 'course_id': x.course_id, 'course_title': x.course.title, 'date': x.date.isoformat(), 'status': x.status} for x in items]})


@bp.get('/notifications')
@auth_required
def notifications():
    user = get_current_user(); items = Notification.query.filter_by(user_id=user.id).order_by(Notification.created_at.desc()).limit(30).all()
    return jsonify({'notifications': [notification_dict(x) for x in items]})


@bp.patch('/notifications/<int:notification_id>/read')
@auth_required
def mark_notification_read(notification_id):
    item = Notification.query.get_or_404(notification_id); user = get_current_user()
    if item.user_id != user.id: return jsonify({'error': 'Not allowed'}), 403
    item.is_read = True; db.session.commit(); return jsonify({'notification': notification_dict(item)})


@bp.get('/announcements')
@auth_required
def announcements():
    user = get_current_user()
    visible = Announcement.query.filter(db.or_(Announcement.audience == 'all', Announcement.audience == user.role)).order_by(Announcement.created_at.desc()).all()
    return jsonify({'announcements': [{'id': x.id, 'title': x.title, 'content': x.content, 'audience': x.audience, 'author': x.author.name, 'created_at': x.created_at.isoformat()} for x in visible]})
