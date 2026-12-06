from datetime import date
from flask import Blueprint, jsonify, request
from ..auth import get_current_user, roles_required
from ..extensions import db
from ..models import User, Teacher, Course, Enrollment, Submission, Assignment, Announcement, Attendance, Student, Notification, Result
from ..utils.serializers import course_dict, submission_dict

bp = Blueprint('admin', __name__)


@bp.get('/teacher/dashboard')
@roles_required('teacher')
def teacher_dashboard():
    user = get_current_user()
    courses = Course.query.filter_by(teacher_id=user.teacher_profile.id).all()
    course_ids = [x.id for x in courses]
    assignments = Assignment.query.filter(Assignment.course_id.in_(course_ids)).all() if course_ids else []
    submissions = Submission.query.join(Assignment).filter(Assignment.course_id.in_(course_ids)).all() if course_ids else []
    return jsonify({'summary': {'courses': len(courses), 'students': len({e.student_id for c in courses for e in c.enrollments}), 'submissions': len(submissions), 'pending_reviews': sum(x.status != 'Graded' for x in submissions)}, 'courses': [course_dict(x) for x in courses], 'submissions': [submission_dict(x) for x in submissions[:10]]})


@bp.get('/teacher/performance')
@roles_required('teacher')
def teacher_performance():
    user = get_current_user()
    courses = Course.query.filter_by(teacher_id=user.teacher_profile.id).all()
    rows = []
    for course in courses:
        scores = [r.percentage for r in Result.query.filter_by(course_id=course.id).all()]
        rows.append({'course_id': course.id, 'course_title': course.title, 'students': len(course.enrollments), 'completion': round(sum(course_dict(course, e.student_id)['progress'] for e in course.enrollments) / len(course.enrollments), 1) if course.enrollments else 0, 'average_score': round(sum(scores) / len(scores), 1) if scores else 0})
    return jsonify({'performance': rows})


@bp.post('/attendance')
@roles_required('teacher', 'admin')
def mark_attendance():
    data = request.get_json(silent=True) or {}
    course = Course.query.get_or_404(data.get('course_id'))
    user = get_current_user()
    if user.role == 'teacher' and course.teacher.user_id != user.id:
        return jsonify({'error': 'You do not own this course'}), 403
    student = Student.query.get_or_404(data.get('student_id'))
    if not Enrollment.query.filter_by(student_id=student.id, course_id=course.id).first():
        return jsonify({'error': 'Attendance can only be recorded for enrolled students'}), 400
    attendance_date = date.fromisoformat(data.get('date')) if data.get('date') else date.today()
    item = Attendance.query.filter_by(student_id=student.id, course_id=course.id, date=attendance_date).first()
    if not item:
        item = Attendance(student_id=student.id, course_id=course.id, date=attendance_date)
        db.session.add(item)
    item.status = data.get('status', 'Present')
    db.session.commit()
    return jsonify({'attendance': {'id': item.id, 'student_id': item.student_id, 'course_id': item.course_id, 'date': item.date.isoformat(), 'status': item.status}})


@bp.get('/admin/dashboard')
@roles_required('admin')
def admin_dashboard():
    users = User.query.all()
    courses = Course.query.all()
    enrollments = Enrollment.query.count()
    return jsonify({'summary': {'total_users': len(users), 'students': sum(x.role == 'student' for x in users), 'teachers': sum(x.role == 'teacher' for x in users), 'courses': len(courses), 'published_courses': sum(x.status in ('published', 'approved') for x in courses), 'pending_courses': sum(x.status == 'pending' for x in courses), 'enrollments': enrollments}, 'courses': [course_dict(x) for x in courses], 'recent_users': [x.to_dict() for x in sorted(users, key=lambda u: u.created_at, reverse=True)[:8]]})


@bp.get('/admin/courses')
@roles_required('admin')
def admin_courses():
    return jsonify({'courses': [course_dict(x) for x in Course.query.order_by(Course.created_at.desc()).all()]})


@bp.patch('/admin/courses/<int:course_id>/status')
@roles_required('admin')
def admin_course_status(course_id):
    course = Course.query.get_or_404(course_id)
    status = (request.get_json(silent=True) or {}).get('status')
    if status not in ('pending', 'published', 'approved', 'archived'):
        return jsonify({'error': 'Invalid course status'}), 400
    course.status = status
    db.session.commit()
    return jsonify({'course': course_dict(course)})


@bp.post('/admin/announcements')
@roles_required('admin')
def create_announcement():
    data = request.get_json(silent=True) or {}
    title, content = (data.get('title') or '').strip(), (data.get('content') or '').strip()
    if not title or not content:
        return jsonify({'error': 'Title and content are required'}), 400
    user = get_current_user()
    announcement = Announcement(author_id=user.id, title=title, content=content, audience=data.get('audience', 'all'))
    db.session.add(announcement)
    audience = announcement.audience
    recipients = User.query.filter(User.role == audience).all() if audience in ('student', 'teacher') else User.query.filter(User.role != 'admin').all()
    for recipient in recipients:
        db.session.add(Notification(user_id=recipient.id, title=title, message=content, notification_type='announcement'))
    db.session.commit()
    return jsonify({'announcement': {'id': announcement.id, 'title': announcement.title, 'content': announcement.content, 'audience': announcement.audience}}), 201


@bp.get('/admin/enrollments')
@roles_required('admin')
def admin_enrollments():
    rows = Enrollment.query.order_by(Enrollment.enrolled_at.desc()).all()
    return jsonify({'enrollments': [{'id': x.id, 'student': x.student.user.name, 'student_id': x.student.id, 'course': x.course.title, 'course_id': x.course.id, 'enrolled_at': x.enrolled_at.isoformat(), 'progress': course_dict(x.course, x.student_id)['progress']} for x in rows]})
