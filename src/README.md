# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Sign up for activities as an authenticated teacher
- View activity participants without signing in

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Create a teacher account. The command prompts for a password and stores only
   a salted password hash in `src/teachers.json`:

   ```
   python src/create_teacher.py advisor
   ```

3. Start the application from the repository root:

   ```
   uvicorn src.app:app --reload
   ```

4. Open http://localhost:8000. Select the account icon, choose **Teacher login**,
   and sign in to register or unregister students.

For production, set `APP_ENV=production` and provide a stable, randomly
generated `SESSION_SECRET` through the deployment environment. The app refuses
to start in production without it and uses secure, HTTP-only, same-site session
cookies. Set `TEACHERS_FILE` if teacher credentials should be stored outside
the default path. Never commit the generated credentials file.

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| POST   | `/auth/login`                                                     | Sign in as a teacher and create a session                           |
| GET    | `/auth/session`                                                   | Check the current teacher session                                   |
| POST   | `/auth/logout`                                                    | End the current teacher session                                     |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Teacher-only student signup                                         |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Teacher-only student removal                                       |

Teacher passwords are stored as salted PBKDF2 hashes in the JSON file. Students
can view activities and participants, but signup and unregister requests
require an authenticated teacher session.

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

All data is stored in memory, which means data will be reset when the server restarts.
