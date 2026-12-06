from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from ..extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='student')
    avatar_url = db.Column(db.String(500))
    status = db.Column(db.String(20), nullable=False, default='active')
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    student_profile = db.relationship('Student', back_populates='user', uselist=False, cascade='all, delete-orphan')
    teacher_profile = db.relationship('Teacher', back_populates='user', uselist=False, cascade='all, delete-orphan')
    notifications = db.relationship('Notification', back_populates='user', cascade='all, delete-orphan')

    def set_password(self, value):
        self.password_hash = generate_password_hash(value)

    def check_password(self, value):
        return check_password_hash(self.password_hash, value)

    def to_dict(self):
        return {'id': self.id, 'name': self.name, 'email': self.email, 'role': self.role, 'avatar_url': self.avatar_url, 'status': self.status}


class Student(db.Model):
    __tablename__ = 'students'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    major = db.Column(db.String(120), default='Computer Science')
    semester = db.Column(db.String(40), default='Semester 1')
    bio = db.Column(db.Text, default='')
    user = db.relationship('User', back_populates='student_profile')
    enrollments = db.relationship('Enrollment', back_populates='student', cascade='all, delete-orphan')
    attempts = db.relationship('QuizAttempt', back_populates='student', cascade='all, delete-orphan')
    submissions = db.relationship('Submission', back_populates='student', cascade='all, delete-orphan')
    attendance = db.relationship('Attendance', back_populates='student', cascade='all, delete-orphan')


class Teacher(db.Model):
    __tablename__ = 'teachers'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    specialization = db.Column(db.String(160), default='Technology & Innovation')
    bio = db.Column(db.Text, default='')
    user = db.relationship('User', back_populates='teacher_profile')
    courses = db.relationship('Course', back_populates='teacher', cascade='all, delete-orphan')


class Course(db.Model):
    __tablename__ = 'courses'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    slug = db.Column(db.String(220), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(80), nullable=False, default='Development')
    level = db.Column(db.String(40), nullable=False, default='Beginner')
    image_url = db.Column(db.String(500), default='https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&w=900&q=80')
    duration = db.Column(db.String(50), default='6 weeks')
    status = db.Column(db.String(30), default='published', nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('teachers.id'), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    teacher = db.relationship('Teacher', back_populates='courses')
    lessons = db.relationship('Lesson', back_populates='course', cascade='all, delete-orphan', order_by='Lesson.order_index')
    materials = db.relationship('StudyMaterial', back_populates='course', cascade='all, delete-orphan')
    quizzes = db.relationship('Quiz', back_populates='course', cascade='all, delete-orphan')
    assignments = db.relationship('Assignment', back_populates='course', cascade='all, delete-orphan')
    enrollments = db.relationship('Enrollment', back_populates='course', cascade='all, delete-orphan')
    attendances = db.relationship('Attendance', back_populates='course', cascade='all, delete-orphan')


class Enrollment(db.Model):
    __tablename__ = 'enrollments'
    __table_args__ = (db.UniqueConstraint('student_id', 'course_id', name='uq_enrollment_student_course'),)
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    enrolled_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at = db.Column(db.DateTime(timezone=True))
    student = db.relationship('Student', back_populates='enrollments')
    course = db.relationship('Course', back_populates='enrollments')


class Lesson(db.Model):
    __tablename__ = 'lessons'
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, default='')
    video_url = db.Column(db.String(500), default='https://www.youtube.com/embed/dQw4w9WgXcQ')
    duration_minutes = db.Column(db.Integer, default=20)
    order_index = db.Column(db.Integer, default=1)
    is_preview = db.Column(db.Boolean, default=False)
    course = db.relationship('Course', back_populates='lessons')
    completions = db.relationship('LessonCompletion', back_populates='lesson', cascade='all, delete-orphan')


class LessonCompletion(db.Model):
    __tablename__ = 'lesson_completions'
    __table_args__ = (db.UniqueConstraint('student_id', 'lesson_id', name='uq_completion_student_lesson'),)
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    lesson_id = db.Column(db.Integer, db.ForeignKey('lessons.id'), nullable=False)
    completed_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    lesson = db.relationship('Lesson', back_populates='completions')


class StudyMaterial(db.Model):
    __tablename__ = 'study_materials'
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    file_url = db.Column(db.String(500), nullable=False)
    material_type = db.Column(db.String(40), default='PDF')
    course = db.relationship('Course', back_populates='materials')


class Quiz(db.Model):
    __tablename__ = 'quizzes'
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, default='')
    duration_minutes = db.Column(db.Integer, default=15)
    passing_score = db.Column(db.Integer, default=60)
    due_date = db.Column(db.DateTime(timezone=True))
    course = db.relationship('Course', back_populates='quizzes')
    questions = db.relationship('QuizQuestion', back_populates='quiz', cascade='all, delete-orphan')
    attempts = db.relationship('QuizAttempt', back_populates='quiz', cascade='all, delete-orphan')


class QuizQuestion(db.Model):
    __tablename__ = 'quiz_questions'
    id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quizzes.id'), nullable=False)
    question_text = db.Column(db.Text, nullable=False)
    options_json = db.Column(db.Text, nullable=False)
    correct_answer = db.Column(db.String(255), nullable=False)
    points = db.Column(db.Integer, default=1)
    quiz = db.relationship('Quiz', back_populates='questions')


class QuizAttempt(db.Model):
    __tablename__ = 'quiz_attempts'
    id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quizzes.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    score = db.Column(db.Integer, default=0)
    total = db.Column(db.Integer, default=0)
    percentage = db.Column(db.Float, default=0)
    status = db.Column(db.String(30), default='Submitted')
    answers_json = db.Column(db.Text, default='{}')
    started_at = db.Column(db.DateTime(timezone=True), default=utcnow)
    submitted_at = db.Column(db.DateTime(timezone=True))
    quiz = db.relationship('Quiz', back_populates='attempts')
    student = db.relationship('Student', back_populates='attempts')


class Assignment(db.Model):
    __tablename__ = 'assignments'
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    instructions = db.Column(db.Text, nullable=False)
    due_date = db.Column(db.DateTime(timezone=True))
    max_marks = db.Column(db.Integer, default=100)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)
    course = db.relationship('Course', back_populates='assignments')
    submissions = db.relationship('Submission', back_populates='assignment', cascade='all, delete-orphan')


class Submission(db.Model):
    __tablename__ = 'submissions'
    __table_args__ = (db.UniqueConstraint('assignment_id', 'student_id', name='uq_submission_assignment_student'),)
    id = db.Column(db.Integer, primary_key=True)
    assignment_id = db.Column(db.Integer, db.ForeignKey('assignments.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    answer_text = db.Column(db.Text, default='')
    file_url = db.Column(db.String(500))
    status = db.Column(db.String(30), default='Submitted')
    marks = db.Column(db.Float)
    feedback = db.Column(db.Text, default='')
    submitted_at = db.Column(db.DateTime(timezone=True), default=utcnow)
    graded_at = db.Column(db.DateTime(timezone=True))
    assignment = db.relationship('Assignment', back_populates='submissions')
    student = db.relationship('Student', back_populates='submissions')


class Result(db.Model):
    __tablename__ = 'results'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    result_type = db.Column(db.String(30), nullable=False)
    reference_id = db.Column(db.Integer)
    title = db.Column(db.String(180), nullable=False)
    score = db.Column(db.Float, default=0)
    total = db.Column(db.Float, default=100)
    percentage = db.Column(db.Float, default=0)
    status = db.Column(db.String(30), default='Pending')
    feedback = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)


class Attendance(db.Model):
    __tablename__ = 'attendance'
    __table_args__ = (db.UniqueConstraint('student_id', 'course_id', 'date', name='uq_attendance_student_course_date'),)
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), default='Present')
    student = db.relationship('Student', back_populates='attendance')
    course = db.relationship('Course', back_populates='attendances')


class Notification(db.Model):
    __tablename__ = 'notifications'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.String(40), default='info')
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)
    user = db.relationship('User', back_populates='notifications')


class Announcement(db.Model):
    __tablename__ = 'announcements'
    id = db.Column(db.Integer, primary_key=True)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    content = db.Column(db.Text, nullable=False)
    audience = db.Column(db.String(30), default='all')
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow)
    author = db.relationship('User')
