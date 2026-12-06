import json
from datetime import datetime, timedelta, timezone, date
from app import create_app
from app.extensions import db
from app.models import User, Student, Teacher, Course, Enrollment, Lesson, StudyMaterial, Quiz, QuizQuestion, Assignment, Attendance, Notification, Announcement, LessonCompletion, QuizAttempt, Result


def user_with_profile(name, email, password, role, **profile):
    user = User.query.filter_by(email=email).first()
    if not user:
        user = User(name=name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
    if role == 'student' and not user.student_profile:
        db.session.add(Student(user_id=user.id, major=profile.get('major', 'Computer Science'), semester=profile.get('semester', 'Semester 3')))
    if role == 'teacher' and not user.teacher_profile:
        db.session.add(Teacher(user_id=user.id, specialization=profile.get('specialization', 'Software Engineering'), bio=profile.get('bio', '')))
    return user


def seed():
    app = create_app()
    with app.app_context():
        admin = user_with_profile('Aarav Menon', 'admin@learnova.local', 'Admin@123', 'admin')
        teacher = user_with_profile('Dr. Maya Chen', 'teacher@learnova.local', 'Teacher@123', 'teacher', specialization='Full-stack Development', bio='Builds learning experiences around practical software engineering.')
        student = user_with_profile('Vamshi Sriram', 'student@learnova.local', 'Student@123', 'student', major='Computer Science', semester='Semester 3')
        db.session.commit()
        teacher_profile = teacher.teacher_profile
        student_profile = student.student_profile
        course = Course.query.filter_by(slug='full-stack-web-development').first()
        if not course:
            course = Course(title='Full-stack Web Development', slug='full-stack-web-development', description='Build production-ready web apps with modern frontend patterns, Python APIs, and SQL databases.', category='Development', level='Intermediate', duration='8 weeks', status='published', teacher_id=teacher_profile.id, image_url='https://images.unsplash.com/photo-1498050108023-c5249f4df085?auto=format&fit=crop&w=1000&q=85')
            db.session.add(course); db.session.flush()
            lessons = [
                ('Orientation & developer workflow', 'Set up a reliable workflow and learn how the pieces of a full-stack product fit together.', 'https://www.youtube.com/embed/Ke90Tje7VS0', 24, True),
                ('React component architecture', 'Use reusable components, props, state, and composition to build maintainable interfaces.', 'https://www.youtube.com/embed/SqcY0GlETPk', 38, False),
                ('Flask REST APIs', 'Design clean endpoints, validate input, and return predictable JSON responses.', 'https://www.youtube.com/embed/Z1RJmh_OqeA', 42, False),
                ('Persistence with SQLAlchemy', 'Model relationships and query application data using an ORM.', 'https://www.youtube.com/embed/4ukO9R4u8iE', 34, False),
                ('Ship a capstone', 'Combine the techniques into a small, polished product with clear documentation.', 'https://www.youtube.com/embed/3PHXvlpOkf4', 46, False),
            ]
            for index, (title, description, video_url, minutes, preview) in enumerate(lessons, 1):
                db.session.add(Lesson(course_id=course.id, title=title, description=description, video_url=video_url, duration_minutes=minutes, order_index=index, is_preview=preview))
            db.session.add(StudyMaterial(course_id=course.id, title='Full-stack course handbook', file_url='https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf', material_type='PDF'))
            db.session.add(StudyMaterial(course_id=course.id, title='React patterns quick reference', file_url='https://react.dev/learn', material_type='WEB'))
            quiz = Quiz(course_id=course.id, title='Frontend Foundations Check-in', description='A short checkpoint on component-based UI development.', duration_minutes=12, passing_score=60, due_date=datetime.now(timezone.utc) + timedelta(days=12))
            db.session.add(quiz); db.session.flush()
            questions = [
                ('What does a React component usually return?', ['A UI description', 'A database table', 'A server port', 'A password hash'], 'A UI description'),
                ('Which HTTP method commonly updates an existing resource?', ['GET', 'PUT', 'TRACE', 'HEAD'], 'PUT'),
                ('What is SQLAlchemy?', ['A Python ORM', 'A CSS framework', 'A browser', 'A test device'], 'A Python ORM'),
            ]
            for text, options, answer in questions:
                db.session.add(QuizQuestion(quiz_id=quiz.id, question_text=text, options_json=json.dumps(options), correct_answer=answer, points=1))
            assignment = Assignment(course_id=course.id, title='Build a course landing page', instructions='Create a responsive landing page for a course of your choice. Include a hero section, outcomes, instructor details, and a clear call to action.', due_date=datetime.now(timezone.utc) + timedelta(days=8), max_marks=100)
            db.session.add(assignment)
        db.session.commit()
        course = Course.query.filter_by(slug='full-stack-web-development').first()
        if not Enrollment.query.filter_by(student_id=student_profile.id, course_id=course.id).first():
            db.session.add(Enrollment(student_id=student_profile.id, course_id=course.id))
        first_lesson = Lesson.query.filter_by(course_id=course.id, order_index=1).first()
        if first_lesson and not LessonCompletion.query.filter_by(student_id=student_profile.id, lesson_id=first_lesson.id).first():
            db.session.add(LessonCompletion(student_id=student_profile.id, lesson_id=first_lesson.id))
        for offset, status in enumerate(['Present', 'Present', 'Present', 'Absent', 'Present']):
            attendance_date = date.today() - timedelta(days=offset + 1)
            if not Attendance.query.filter_by(student_id=student_profile.id, course_id=course.id, date=attendance_date).first():
                db.session.add(Attendance(student_id=student_profile.id, course_id=course.id, date=attendance_date, status=status))
        if not Notification.query.filter_by(user_id=student.id, title='Welcome to Learnova').first():
            db.session.add(Notification(user_id=student.id, title='Welcome to Learnova', message='Your learning workspace is ready. Start with Orientation & developer workflow.', notification_type='welcome'))
            db.session.add(Notification(user_id=student.id, title='New assignment posted', message='Build a course landing page is due in 8 days.', notification_type='assignment'))
        if not Announcement.query.filter_by(title='Welcome to the new semester').first():
            db.session.add(Announcement(author_id=admin.id, title='Welcome to the new semester', content='Explore your learning path, join a course, and keep your weekly momentum going.', audience='all'))
        db.session.commit()
        print('Seed complete.')
        print('Admin:   admin@learnova.local / Admin@123')
        print('Teacher: teacher@learnova.local / Teacher@123')
        print('Student: student@learnova.local / Student@123')


if __name__ == '__main__':
    seed()
