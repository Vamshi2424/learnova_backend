import json
from datetime import datetime


def iso(value):
    return value.isoformat() if value else None


def user_dict(user):
    return user.to_dict() if user else None


def teacher_dict(teacher):
    if not teacher:
        return None
    return {'id': teacher.id, 'user_id': teacher.user_id, 'name': teacher.user.name, 'email': teacher.user.email, 'specialization': teacher.specialization, 'bio': teacher.bio}


def lesson_dict(lesson, student_id=None):
    completed = False
    if student_id is not None:
        completed = any(c.student_id == student_id for c in lesson.completions)
    return {'id': lesson.id, 'course_id': lesson.course_id, 'title': lesson.title, 'description': lesson.description, 'video_url': lesson.video_url, 'duration_minutes': lesson.duration_minutes, 'order_index': lesson.order_index, 'is_preview': lesson.is_preview, 'completed': completed}


def course_dict(course, student_id=None, detailed=False):
    total = len(course.lessons)
    complete = 0
    if student_id is not None:
        complete = sum(any(item.student_id == student_id for item in lesson.completions) for lesson in course.lessons)
    data = {'id': course.id, 'title': course.title, 'slug': course.slug, 'description': course.description, 'category': course.category, 'level': course.level, 'image_url': course.image_url, 'duration': course.duration, 'status': course.status, 'teacher': teacher_dict(course.teacher), 'enrollment_count': len(course.enrollments), 'lesson_count': total, 'progress': round((complete / total) * 100) if total else 0, 'created_at': iso(course.created_at)}
    if detailed:
        data['lessons'] = [lesson_dict(x, student_id) for x in course.lessons]
        data['materials'] = [material_dict(x) for x in course.materials]
        data['quizzes'] = [quiz_dict(x, include_answers=False) for x in course.quizzes]
        data['assignments'] = [assignment_dict(x, student_id) for x in course.assignments]
    return data


def material_dict(material):
    return {'id': material.id, 'course_id': material.course_id, 'title': material.title, 'file_url': material.file_url, 'material_type': material.material_type}


def quiz_dict(quiz, include_answers=False):
    questions = []
    for q in quiz.questions:
        item = {'id': q.id, 'question_text': q.question_text, 'options': json.loads(q.options_json), 'points': q.points}
        if include_answers:
            item['correct_answer'] = q.correct_answer
        questions.append(item)
    return {'id': quiz.id, 'course_id': quiz.course_id, 'title': quiz.title, 'description': quiz.description, 'duration_minutes': quiz.duration_minutes, 'passing_score': quiz.passing_score, 'due_date': iso(quiz.due_date), 'question_count': len(questions), 'questions': questions}


def assignment_dict(assignment, student_id=None):
    own = next((x for x in assignment.submissions if x.student_id == student_id), None) if student_id else None
    return {'id': assignment.id, 'course_id': assignment.course_id, 'course_title': assignment.course.title, 'title': assignment.title, 'instructions': assignment.instructions, 'due_date': iso(assignment.due_date), 'max_marks': assignment.max_marks, 'created_at': iso(assignment.created_at), 'submission': submission_dict(own) if own else None}


def submission_dict(submission):
    if not submission:
        return None
    return {'id': submission.id, 'assignment_id': submission.assignment_id, 'student_id': submission.student_id, 'student_name': submission.student.user.name if submission.student else None, 'assignment_title': submission.assignment.title if submission.assignment else None, 'answer_text': submission.answer_text, 'file_url': submission.file_url, 'status': submission.status, 'marks': submission.marks, 'feedback': submission.feedback, 'submitted_at': iso(submission.submitted_at), 'graded_at': iso(submission.graded_at)}


def notification_dict(item):
    return {'id': item.id, 'title': item.title, 'message': item.message, 'notification_type': item.notification_type, 'is_read': item.is_read, 'created_at': iso(item.created_at)}


def result_dict(item):
    return {'id': item.id, 'student_id': item.student_id, 'course_id': item.course_id, 'result_type': item.result_type, 'reference_id': item.reference_id, 'title': item.title, 'score': item.score, 'total': item.total, 'percentage': item.percentage, 'status': item.status, 'feedback': item.feedback, 'created_at': iso(item.created_at)}
