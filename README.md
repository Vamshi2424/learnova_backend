# AI-Powered Student Learning Platform with Intelligent Chatbot Assistance


A modern, responsive full-stack LMS built with React, Vite, Flask, SQLAlchemy, MySQL (with SQLite development fallback), JWT authentication, and role-based access control.

Learnova supports three roles:

- **Student** — discover courses, enroll, watch lessons, mark progress, download study materials, take quizzes, submit assignments, view results, attendance, notifications, and use the AI study assistant.
- **Teacher** — create courses, add lessons and resources, build quizzes and questions, post assignments, review submissions, grade work, give feedback, and review learner performance.
- **Admin** — monitor system statistics, manage users, approve/archive courses, inspect enrollments, and publish announcements.

## Project structure

```text
slm/
├── backend/
│   ├── app/
│   │   ├── models/             SQLAlchemy models and relationships
│   │   ├── routes/             Auth, learning, assessment, admin, and AI APIs
│   │   ├── services/           AI service abstraction
│   │   ├── utils/              JSON serializers
│   │   ├── __init__.py         Flask application factory
│   │   ├── auth.py             JWT and role guards
│   │   └── extensions.py       SQLAlchemy and JWT extensions
│   ├── database.db             Optional SQLite fallback database
│   ├── config.py
│   ├── requirements.txt
│   ├── run.py
│   └── seed.py
├── frontend/
│   ├── src/
│   │   ├── components/         Shared navigation, cards, layout, and UI
│   │   ├── pages/              Student, teacher, admin, auth, quiz, and AI pages
│   │   ├── services/            Axios API client
│   │   ├── context/             Authentication context
│   │   ├── hooks/               Toast and API error helpers
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── styles.css
│   ├── package.json
│   └── vite.config.js
├── .env.example
├── .gitignore
└── README.md
```

## Technology stack

- **Frontend:** React, JavaScript, HTML5, CSS3, React Router, Axios, Recharts, Lucide icons
- **Backend:** Python, Flask, Flask-CORS, Flask-JWT-Extended
- **Database:** MySQL 8+ through PyMySQL and Flask-SQLAlchemy; SQLite remains available as a local fallback
- **Security:** Password hashing with Werkzeug, JWT access tokens, protected routes, role-based authorization, environment-based secrets
- **AI:** Separate Flask service abstraction with a deterministic local mock provider. Replace the mock implementation with an LLM provider later without changing the React experience.

## Requirements

- Python 3.11 or newer
- Node.js 20.19+ (or Node.js 22.12+) and npm; this matches the pinned Vite 8 toolchain
- PowerShell on Windows, or an equivalent shell on another platform

## Setup

### 1. Create environment values

Copy `.env.example` to `.env` in the project root and replace the development secrets with long random values:

```powershell
Copy-Item .env.example .env
```

Important variables:

```dotenv
FLASK_ENV=development
SECRET_KEY=replace-with-a-long-random-secret
JWT_SECRET_KEY=replace-with-a-different-jwt-secret

# Recommended MySQL configuration
DB_DIALECT=mysql
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_DATABASE=student_lms
MYSQL_USER=root
MYSQL_PASSWORD=enter-your-local-mysql-password

# Optional alternative: use one full SQLAlchemy URL instead of MYSQL_* variables.
# DATABASE_URL=mysql+pymysql://root:your_password@127.0.0.1:3306/student_lms?charset=utf8mb4

CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
VITE_API_URL=/api
AI_PROVIDER=mock
AI_API_KEY=
```

MySQL 8+ is supported through PyMySQL. Create the `student_lms` database before seeding, then enter your local MySQL password in `.env`. The app also supports the existing SQLite fallback with `DATABASE_URL=sqlite:///backend/database.db`; relative SQLite paths resolve from the project root.

### 2. Install backend dependencies

From the project root:

```powershell
cd backend 
python -m venv .venv
\venv\Scripts\activate
pip install -r requirements.txt
```

If you already created `.venv`, run only the install command.

### 3. Initialize and seed the database

The seed script is idempotent and creates demo users, a full-stack course, lessons, a quiz, an assignment, enrollment, attendance, notifications, and an announcement.

For MySQL, create the database once using a MySQL client:

```sql
CREATE DATABASE student_lms CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Then set `MYSQL_PASSWORD` in `.env` and run:

```powershell
python seed.py
```

If you do not have MySQL credentials ready yet, leave the current `.env` SQLite URL in place and the project will continue using `backend/database.db` for local development.

### 4. Start the Flask API

Use the Flask CLI with no reloader for a stable local process:

```powershell
$env:PYTHONPATH = 'backend'
.\venv\Scripts\flask.exe --app app:create_app run --host=127.0.0.1 --port=5000 --no-reload
```

The API is available at `http://127.0.0.1:5000`.

Health check:

```text
GET http://127.0.0.1:5000/
```

Expected response:

```json
{"name":"Student LMS API","status":"online","version":"1.0.0"}
```

### 5. Install and start the React frontend

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

The Vite development server proxies `/api` requests to Flask on port `5000`, so no frontend CORS URL changes are required for local development.

For a production bundle:

```powershell
cd frontend
npm run build
npm run preview
```

## Demo accounts

All seeded demo passwords are for local development only.

| Role | Email | Password |
|---|---|---|
| Student | `student@learnova.local` | `Student@123` |
| Teacher | `teacher@learnova.local` | `Teacher@123` |
| Admin | `admin@learnova.local` | `Admin@123` |

## Main API endpoints

All application endpoints are under `/api`. Protected endpoints require:

```text
Authorization: Bearer <JWT token>
```

### Authentication

| Method | Endpoint | Access |
|---|---|---|
| POST | `/api/auth/register` | Public |
| POST | `/api/auth/login` | Public |
| POST | `/api/auth/logout` | Authenticated |
| GET | `/api/auth/me` | Authenticated |
| GET | `/api/users` | Admin |
| PATCH | `/api/users/<id>/status` | Admin |

### Courses and learning

| Method | Endpoint | Access |
|---|---|---|
| GET | `/api/courses` | Public; supports `search`, `category`, `level` |
| GET | `/api/courses/<id>` | Authenticated |
| POST | `/api/courses` | Teacher/Admin |
| PUT | `/api/courses/<id>` | Course owner/Admin |
| DELETE | `/api/courses/<id>` | Course owner/Admin; archives course |
| POST | `/api/courses/<id>/enroll` | Student |
| GET | `/api/student/courses` | Student |
| GET | `/api/courses/<id>/lessons` | Authenticated |
| POST | `/api/lessons` | Teacher/Admin |
| POST | `/api/lessons/<id>/complete` | Student |
| POST | `/api/materials` | Teacher/Admin |
| GET | `/api/student/dashboard` | Student |
| GET | `/api/student/progress` | Student |
| GET | `/api/student/attendance` | Student |
| POST | `/api/attendance` | Teacher/Admin |
| GET | `/api/notifications` | Authenticated |
| PATCH | `/api/notifications/<id>/read` | Notification owner |
| GET | `/api/announcements` | Authenticated |

### Quizzes, assignments, and results

| Method | Endpoint | Access |
|---|---|---|
| POST | `/api/quizzes` | Teacher/Admin |
| GET | `/api/quizzes/<id>` | Authenticated |
| POST | `/api/quizzes/<id>/questions` | Teacher/Admin |
| POST | `/api/quizzes/<id>/submit` | Student |
| GET | `/api/student/results` | Student |
| GET | `/api/assignments` | Authenticated |
| POST | `/api/assignments` | Teacher/Admin |
| POST | `/api/assignments/<id>/submit` | Student |
| GET | `/api/teacher/submissions` | Teacher/Admin |
| PATCH | `/api/submissions/<id>/grade` | Teacher/Admin |

### Teacher, admin, and AI

| Method | Endpoint | Access |
|---|---|---|
| GET | `/api/teacher/dashboard` | Teacher |
| GET | `/api/teacher/performance` | Teacher |
| GET | `/api/admin/dashboard` | Admin |
| GET | `/api/admin/courses` | Admin |
| PATCH | `/api/admin/courses/<id>/status` | Admin |
| GET | `/api/admin/enrollments` | Admin |
| POST | `/api/admin/announcements` | Admin |
| POST | `/api/ai/ask` | Authenticated |
| POST | `/api/ai/practice` | Authenticated |

## Database model

The SQLite schema contains the requested tables and one supporting table for reliable lesson progress:

- `users`
- `students`
- `teachers`
- `courses`
- `enrollments`
- `lessons`
- `lesson_completions` — unique student/lesson completion records
- `study_materials`
- `quizzes`
- `quiz_questions`
- `quiz_attempts`
- `assignments`
- `submissions`
- `results`
- `attendance`
- `notifications`
- `announcements`

Relationships and unique constraints are defined in `backend/app/models/__init__.py`. Course progress is calculated as:

```text
completed lesson count / total lesson count * 100
```

## Security notes

- Passwords are stored as Werkzeug password hashes, never plain text.
- JWT identity and role claims protect API access.
- Server-side role guards prevent students from calling teacher/admin endpoints.
- CORS is restricted to `CORS_ORIGINS`; set this to the deployed frontend origin(s) before production.
- In development, local fallback secrets are allowed for convenience. Outside development, `SECRET_KEY` and `JWT_SECRET_KEY` are mandatory and placeholder values fail startup.
- Secrets are loaded from `.env`; do not commit `.env` or production credentials.
- Student course detail/lesson access and enrollment require a published or approved course.
- Attendance is only recorded for students enrolled in the selected course, and announcements are filtered by audience.
- The mock AI provider does not call an external service or send user data anywhere.
- MySQL credentials are read from `.env`; they are never hardcoded in the application.
- Profile & settings includes a role-aware Dashboard button and a Log out button.
- Replace the development demo credentials before deploying.

## Verification performed

Backend verification includes:

```powershell
.\.venv\Scripts\python.exe -m compileall -q backend
$env:PYTHONPATH = 'backend'
.\.venv\Scripts\python.exe -c "from app import create_app; app=create_app(); print(sum(1 for _ in app.url_map.iter_rules()))"
```

The representative API smoke flow verifies:

- Student login
- Public course browsing
- Student dashboard data
- Student-to-teacher role protection (`403`)
- Course detail, lessons, and quizzes
- Automatic quiz scoring and result persistence
- Admin login and dashboard statistics

Frontend verification:

```powershell
cd frontend
npm run build
```

## Notes for extending the project

- Add file upload storage by replacing the `file_url` fields with a storage service adapter.
- Add an LLM implementation beside `backend/app/services/ai_service.py` and select it using `AI_PROVIDER`.
- Add refresh tokens, rate limiting, stricter CORS, and production WSGI serving before deployment.
- Add automated pytest and React testing-library suites as the next quality layer.

## Frontend Repository
link: https://github.com/Vamshi2424/learnova_ui.git

## Demo video
link: https://lnkd.in/p/dcKHsJ24
