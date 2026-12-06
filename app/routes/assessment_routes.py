import json
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
from ..auth import get_current_user, roles_required
from ..extensions import db
from ..models import Course, Enrollment, Quiz, QuizQuestion, QuizAttempt, Assignment, Submission, Result, Notification
from ..utils.serializers import assignment_dict, quiz_dict, result_dict, submission_dict

bp = Blueprint('assessments', __name__)


def student_for_user(user):
    return user.student_profile if user and user.student_profile else None


def notify(user_id, title, message, kind='result'):
    db.session.add(Notification(user_id=user_id, title=title, message=message, notification_type=kind))


@bp.get('/quizzes/<int:quiz_id>')
@roles_required('student', 'teacher', 'admin')
def get_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    return jsonify({'quiz': quiz_dict(quiz, include_answers=False)})


@bp.post('/quizzes')
@roles_required('teacher', 'admin')
def create_quiz():
    data = request.get_json(silent=True) or {}
    course = Course.query.get_or_404(data.get('course_id'))
    user = get_current_user()
    if user.role == 'teacher' and course.teacher.user_id != user.id:
        return jsonify({'error': 'You do not own this course'}), 403
    quiz = Quiz(course_id=course.id, title=(data.get('title') or 'New quiz').strip(), description=data.get('description', ''), duration_minutes=int(data.get('duration_minutes', 15)), passing_score=int(data.get('passing_score', 60)))
    db.session.add(quiz)
    db.session.commit()
    return jsonify({'quiz': quiz_dict(quiz)}), 201


@bp.post('/quizzes/<int:quiz_id>/questions')
@roles_required('teacher', 'admin')
def add_quiz_question(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    user = get_current_user()
    if user.role == 'teacher' and quiz.course.teacher.user_id != user.id:
        return jsonify({'error': 'You do not own this course'}), 403
    data = request.get_json(silent=True) or {}
    options = data.get('options') or []
    if not data.get('question_text') or not isinstance(options, list) or len(options) < 2 or not data.get('correct_answer'):
        return jsonify({'error': 'Question text, at least two options, and a correct answer are required'}), 400
    question = QuizQuestion(quiz_id=quiz.id, question_text=data['question_text'], options_json=json.dumps(options), correct_answer=data['correct_answer'], points=int(data.get('points', 1)))
    db.session.add(question)
    db.session.commit()
    return jsonify({'quiz': quiz_dict(quiz)}), 201


@bp.post('/quizzes/<int:quiz_id>/submit')
@roles_required('student')
def submit_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    student = student_for_user(get_current_user())
    if not student or not Enrollment.query.filter_by(student_id=student.id, course_id=quiz.course_id).first():
        return jsonify({'error': 'Enroll in this course before taking the quiz'}), 403
    data = request.get_json(silent=True) or {}
    answers = data.get('answers') or {}
    total = sum(q.points for q in quiz.questions)
    score = sum(q.points for q in quiz.questions if str(answers.get(str(q.id), answers.get(q.id, ''))).strip() == q.correct_answer)
    percentage = round((score / total) * 100, 1) if total else 0
    passed = percentage >= quiz.passing_score
    attempt = QuizAttempt(quiz_id=quiz.id, student_id=student.id, score=score, total=total, percentage=percentage, status='Passed' if passed else 'Needs review', answers_json=json.dumps(answers), submitted_at=datetime.now(timezone.utc))
    db.session.add(attempt)
    db.session.flush()
    db.session.add(Result(student_id=student.id, course_id=quiz.course_id, result_type='quiz', reference_id=quiz.id, title=quiz.title, score=score, total=total, percentage=percentage, status='Passed' if passed else 'Needs review'))
    notify(student.user_id, 'Quiz result available', f'You scored {score}/{total} on {quiz.title}.', 'quiz')
    db.session.commit()
    return jsonify({'attempt': {'id': attempt.id, 'score': score, 'total': total, 'percentage': percentage, 'status': attempt.status, 'submitted_at': attempt.submitted_at.isoformat()}, 'result': 'Passed' if passed else 'Needs review'})


@bp.get('/student/results')
@roles_required('student')
def student_results():
    student = student_for_user(get_current_user())
    results = Result.query.filter_by(student_id=student.id).order_by(Result.created_at.desc()).all()
    attempts = QuizAttempt.query.filter_by(student_id=student.id).order_by(QuizAttempt.submitted_at.desc()).all()
    return jsonify({'results': [result_dict(x) for x in results], 'attempts': [{'id': x.id, 'quiz_id': x.quiz_id, 'quiz_title': x.quiz.title, 'score': x.score, 'total': x.total, 'percentage': x.percentage, 'status': x.status, 'submitted_at': x.submitted_at.isoformat() if x.submitted_at else None} for x in attempts]})


@bp.get('/assignments')
@roles_required('student', 'teacher', 'admin')
def assignments():
    user = get_current_user()
    if user.role == 'student':
        student = student_for_user(user)
        items = Assignment.query.join(Course).join(Enrollment, Enrollment.course_id == Course.id).filter(Enrollment.student_id == student.id).order_by(Assignment.due_date.asc()).all()
        return jsonify({'assignments': [assignment_dict(x, student.id) for x in items]})
    if user.role == 'teacher':
        items = Assignment.query.join(Course).filter(Course.teacher_id == user.teacher_profile.id).order_by(Assignment.due_date.asc()).all()
    else:
        items = Assignment.query.order_by(Assignment.due_date.asc()).all()
    return jsonify({'assignments': [assignment_dict(x) for x in items]})


@bp.post('/assignments')
@roles_required('teacher', 'admin')
def create_assignment():
    data = request.get_json(silent=True) or {}
    course = Course.query.get_or_404(data.get('course_id'))
    user = get_current_user()
    if user.role == 'teacher' and course.teacher.user_id != user.id:
        return jsonify({'error': 'You do not own this course'}), 403
    due = None
    if data.get('due_date'):
        try: due = datetime.fromisoformat(data['due_date'].replace('Z', '+00:00'))
        except ValueError: return jsonify({'error': 'Due date must be ISO formatted'}), 400
    assignment = Assignment(course_id=course.id, title=(data.get('title') or 'New assignment').strip(), instructions=data.get('instructions', ''), due_date=due, max_marks=int(data.get('max_marks', 100)))
    db.session.add(assignment)
    for enrollment in course.enrollments:
        notify(enrollment.student.user_id, 'New assignment posted', f'{assignment.title} is now available in {course.title}.', 'assignment')
    db.session.commit()
    return jsonify({'assignment': assignment_dict(assignment)}), 201


@bp.post('/assignments/<int:assignment_id>/submit')
@roles_required('student')
def submit_assignment(assignment_id):
    assignment = Assignment.query.get_or_404(assignment_id)
    student = student_for_user(get_current_user())
    if not Enrollment.query.filter_by(student_id=student.id, course_id=assignment.course_id).first():
        return jsonify({'error': 'Enroll in this course before submitting'}), 403
    data = request.get_json(silent=True) or {}
    submission = Submission.query.filter_by(assignment_id=assignment.id, student_id=student.id).first()
    if not submission:
        submission = Submission(assignment_id=assignment.id, student_id=student.id)
        db.session.add(submission)
    submission.answer_text = (data.get('answer_text') or '').strip()
    submission.file_url = data.get('file_url')
    submission.status = 'Submitted'
    submission.submitted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({'submission': submission_dict(submission), 'message': 'Assignment submitted successfully'})


@bp.get('/teacher/submissions')
@roles_required('teacher', 'admin')
def teacher_submissions():
    user = get_current_user()
    query = Submission.query.join(Assignment).join(Course)
    if user.role == 'teacher': query = query.filter(Course.teacher_id == user.teacher_profile.id)
    return jsonify({'submissions': [submission_dict(x) for x in query.order_by(Submission.submitted_at.desc()).all()]})


@bp.patch('/submissions/<int:submission_id>/grade')
@roles_required('teacher', 'admin')
def grade_submission(submission_id):
    submission = Submission.query.get_or_404(submission_id)
    user = get_current_user()
    if user.role == 'teacher' and submission.assignment.course.teacher_id != user.teacher_profile.id:
        return jsonify({'error': 'You do not own this assignment'}), 403
    data = request.get_json(silent=True) or {}
    try: marks = float(data.get('marks'))
    except (ValueError, TypeError): return jsonify({'error': 'Marks must be a number'}), 400
    if marks < 0 or marks > submission.assignment.max_marks: return jsonify({'error': 'Marks must be within the assignment range'}), 400
    submission.marks = marks; submission.feedback = data.get('feedback', ''); submission.status = 'Graded'; submission.graded_at = datetime.now(timezone.utc)
    percentage = round(marks / submission.assignment.max_marks * 100, 1) if submission.assignment.max_marks else 0
    db.session.add(Result(student_id=submission.student_id, course_id=submission.assignment.course_id, result_type='assignment', reference_id=submission.assignment.id, title=submission.assignment.title, score=marks, total=submission.assignment.max_marks, percentage=percentage, status='Graded', feedback=submission.feedback))
    notify(submission.student.user_id, 'Assignment graded', f'{submission.assignment.title} was graded at {marks}/{submission.assignment.max_marks}.', 'assignment')
    db.session.commit()
    return jsonify({'submission': submission_dict(submission)})
