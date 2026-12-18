# FastAPI Calculator E2E Application

## Project Overview

This project is a complete calculator web application developed
incrementally throughout the course.

Module 14 extends the authentication frontend developed in Module 13
with complete BREAD functionality for managing user-specific calculations.

The application integrates FastAPI, PostgreSQL, SQLAlchemy, Pydantic,
JWT authentication, HTML, CSS, JavaScript, Playwright, Docker and
GitHub Actions.

## Project Links

- GitHub: https://github.com/rajaramnpatil/python-calculator-e2e
- Docker Hub: https://hub.docker.com/r/rajaramnpatil/python-orm-calculation-e2e
- GitHub Actions: https://github.com/rajaramnpatil/python-calculator-e2e/actions

## Application Features

### User Registration and Authentication

- User registration with username, email and password.
- Email-based login and JWT authentication.
- Secure password hashing using bcrypt.
- Duplicate user validation.
- Client-side and server-side input validation.
- Authenticated user profile retrieval.
- Browser session restoration and sign-out.

### Calculation BREAD Functionality

| Operation | Functionality |
|---|---|
| Browse | Display all calculations belonging to the authenticated user |
| Read | Display details of an individual calculation |
| Edit | Update operands and operation and recalculate the result |
| Add | Create and persist a new calculation |
| Delete | Remove a calculation after confirmation |

The application supports addition, subtraction, multiplication
and division, including negative numbers and decimal values.

### Frontend Features

- Responsive registration and login pages.
- Authenticated calculation dashboard.
- Calculation history and individual calculation details.
- Add and edit forms.
- Edit cancellation and delete confirmation.
- Success and error messages.
- Client-side numeric and operation validation.
- Division-by-zero prevention.
- JWT session management.
- User-specific calculation history.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.14 | Application development |
| FastAPI | REST API and web application |
| Pydantic | Request and response validation |
| SQLAlchemy | Object-relational mapping |
| PostgreSQL 17 | Persistent database |
| Jinja2 | HTML templates |
| HTML, CSS and JavaScript | Frontend |
| bcrypt | Password hashing |
| PyJWT | JWT authentication |
| pytest and pytest-cov | Automated testing and coverage |
| Playwright | End-to-end browser testing |
| Docker and Docker Compose | Containerization |
| GitHub Actions | CI/CD automation |
| Trivy | Container vulnerability scanning |

## Application Architecture

```mermaid
flowchart TD
    A[Web Browser] --> B[Registration and Login Pages]
    A --> C[Calculation Dashboard]
    B --> D[Authentication API]
    C --> E[Calculation BREAD API]
    D --> F[Pydantic Validation and JWT Authentication]
    E --> F
    F --> G[Business Logic and Calculation Factory]
    G --> H[SQLAlchemy ORM]
    H --> I[PostgreSQL Database]
```

The frontend communicates with the REST APIs using JSON requests.
The backend validates user inputs, verifies authentication,
enforces data ownership and performs database operations.

The calculation factory and SQLAlchemy polymorphic models allow
different arithmetic operations to share a common data model.

## Project Structure

```text
python-calculator-e2e/
├── .github/
│   └── workflows/
│       └── test.yml
├── app/
│   ├── auth/
│   │   ├── dependencies.py
│   │   └── tokens.py
│   ├── factories/
│   │   └── calculation.py
│   ├── models/
│   │   ├── user.py
│   │   └── calculation.py
│   ├── operations/
│   ├── routes/
│   │   ├── users.py
│   │   ├── calculations.py
│   │   └── pages.py
│   ├── schemas/
│   ├── services/
│   │   └── calculation.py
│   ├── static/
│   │   ├── css/
│   │   │   ├── styles.css
│   │   │   └── dashboard.css
│   │   └── js/
│   │       ├── auth.js
│   │       ├── register.js
│   │       ├── login.js
│   │       └── dashboard.js
│   ├── templates/
│   │   ├── base.html
│   │   ├── register.html
│   │   ├── login.html
│   │   └── dashboard.html
│   ├── config.py
│   ├── database.py
│   └── database_init.py
├── tests/
│   ├── unit/
│   ├── integration/
│   │   ├── test_calculation_dashboard.py
│   │   ├── test_calculation_bread_api.py
│   │   └── test_calculation_bread_postgres.py
│   ├── e2e/
│   │   ├── conftest.py
│   │   ├── test_authentication_e2e.py
│   │   └── test_calculation_bread_e2e.py
│   └── conftest.py
├── .env.sample
├── Dockerfile
├── docker-compose.yml
├── main.py
├── pytest.ini
├── requirements.txt
└── README.md
```

## REST API Endpoints

### User Management

| Method | Endpoint | Description |
|---|---|---|
| POST | /register | Register a user |
| POST | /login | Authenticate using email and return JWT |
| POST | /users/register | User registration API |
| POST | /users/login | Username-based authentication |
| GET | /users/me | Retrieve authenticated user profile |

### Calculation BREAD

All calculation endpoints require a valid Bearer token.

| Method | Endpoint | Operation | Success Status |
|---|---|---|---|
| GET | /calculations | Browse | 200 |
| GET | /calculations/{id} | Read | 200 |
| PUT | /calculations/{id} | Edit | 200 |
| POST | /calculations | Add | 201 |
| DELETE | /calculations/{id} | Delete | 204 |

Example calculation request:

```json
{
  "a": 20,
  "b": 5,
  "type": "multiply"
}
```

The server calculates the result and identifies the owner using
the authenticated user's JWT.

Supported operation values:

- add
- subtract
- multiply
- divide

### Error Handling

| HTTP Status | Description |
|---|---|
| 401 | Invalid or missing access token |
| 404 | Calculation not found or unavailable to the current user |
| 409 | Duplicate username or email |
| 422 | Invalid request data or calculation result |
| 500 | Internal application or database error |
| 503 | Authentication or database service unavailable |

## Security and Data Ownership

Passwords are hashed using bcrypt before they are stored.

Successful authentication generates a signed JWT access token
with an expiration time. The frontend stores the token in
sessionStorage and sends it in the Authorization header:

```text
Authorization: Bearer <access_token>
```

The application verifies the token on protected requests.

Calculations are associated with the authenticated user through
a database foreign key. Users cannot browse, read, update or
delete calculations belonging to another user.

Both client-side and server-side validation are implemented.
The backend remains responsible for enforcing security,
calculation correctness and data integrity.

Signing out removes the stored browser token. An already-issued
JWT remains valid until its expiration.

For production use, deploy behind HTTPS, manage secrets securely
and review browser token-storage and session-revocation policies.

## Local Installation

### Prerequisites

- Python 3.14
- Git
- Docker
- Docker Compose

### Clone the repository

```bash
git clone https://github.com/rajaramnpatil/python-calculator-e2e.git

cd python-calculator-e2e
```

### Create and activate a virtual environment

```bash
python3.14 -m venv venv

source venv/bin/activate
```

### Install dependencies

```bash
python -m pip install --upgrade pip

python -m pip install -r requirements.txt
```

### Configure environment variables

For a new installation, copy the environment template:

```bash
cp .env.sample .env
```

Configure the following values in .env:

```env
APP_NAME="FastAPI Calculator E2E Application"
APP_ENV=development
DEBUG=false
LOG_LEVEL=INFO

DB_HOST=localhost
DB_PORT=5433
DB_NAME=FastAPI_db
DB_USER=postgres
DB_PASSWORD=your_database_password

JWT_SECRET_KEY=your_generated_secret_key
JWT_EXPIRATION_MINUTES=30

WEB_PORT=8004
POSTGRES_HOST_PORT=5433
```

Generate a random JWT signing key:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Save the generated key in the local .env file.

Do not commit database credentials or JWT signing keys.

### Start PostgreSQL

For a fresh environment:

```bash
docker compose up -d db
```

Alternatively, reuse an existing PostgreSQL development container
with the appropriate connection settings.

The default PostgreSQL container port is 5432, while the
local configuration maps it to host port 5433.

### Initialize the database

```bash
python -c "from app.database_init import initialize_database; initialize_database()"
```

### Start the application

```bash
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8004
```

## Access the Application

| Page | URL |
|---|---|
| Registration | http://localhost:8004/register |
| Login | http://localhost:8004/login |
| Calculation Dashboard | http://localhost:8004/dashboard |
| Swagger UI | http://localhost:8004/docs |
| ReDoc | http://localhost:8004/redoc |
| Health Check | http://localhost:8004/health |
| Readiness Check | http://localhost:8004/ready |

## Manual Validation

1. Register a new account and sign in.
2. Select Manage calculations from the authenticated profile.
3. Add a calculation using 20 and 5 with multiplication.
4. Confirm that the calculated result is 100.
5. Browse the calculation history.
6. Select View to inspect the calculation details.
7. Edit the calculation to 40 divided by 2.
8. Verify that the updated result is 20.
9. Refresh the page and confirm the changes are retained.
10. Attempt division by zero and verify the validation error.
11. Delete the calculation using the confirmation dialog.
12. Verify that other calculations remain unchanged.
13. Sign in as another user and confirm user data isolation.
14. Sign out and confirm protected data is no longer accessible.

## Automated Testing

### Unit and Integration Tests

Execute the complete backend test suite:

```bash
python -m pytest
```

Run individual test suites:

```bash
python -m pytest tests/unit -v --no-cov

python -m pytest tests/integration -v --no-cov
```

The complete backend suite enforces 100% statement and branch
coverage using pytest-cov.

Coverage reports are available at:

- htmlcov/index.html
- coverage.xml

### Playwright End-to-End Tests

Install Chromium:

```bash
python -m playwright install chromium
```

Create a dedicated PostgreSQL container for local E2E testing:

```bash
docker run -d --rm \
  --name module14_e2e_postgres \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=e2e_test_password \
  -e POSTGRES_DB=FastAPI_e2e \
  -p 127.0.0.1:5434:5432 \
  postgres:17-bookworm
```

Verify database readiness:

```bash
docker exec module14_e2e_postgres \
  pg_isready -U postgres -d FastAPI_e2e
```

Run all browser tests:

```bash
python -m pytest tests/e2e -v --no-cov
```

Run calculation browser tests only:

```bash
python -m pytest tests/e2e/test_calculation_bread_e2e.py -v --no-cov
```

The pytest fixtures automatically start and stop a FastAPI server,
launch Chromium and create independent browser sessions.

A separate PostgreSQL database prevents end-to-end testing
from modifying the existing development database.

Stop the temporary test database after testing:

```bash
docker stop module14_e2e_postgres
```

### Playwright Calculation Test Scenarios

| Scenario | Tests |
|---|---:|
| Complete BREAD lifecycle, persistence and cancellation | 1 |
| All four calculation types | 4 |
| Client-side input validation | 4 |
| Server-side validation | 1 |
| Missing calculation error | 1 |
| Unauthenticated access | 1 |
| Invalid JWT session | 1 |
| Dashboard sign-out | 1 |
| Cross-user calculation ownership | 1 |
| Total calculation E2E tests | 15 |

The eight authentication tests from Module 13 are also retained.

## Final Test Results

| Metric | Result |
|---|---:|
| Unit and integration tests | 664 passed |
| Authentication E2E tests | 8 passed |
| Calculation E2E tests | 15 passed |
| Total Playwright E2E tests | 23 passed |
| Total passing tests | 687 |
| Covered Python statements | 636 / 636 |
| Covered Python branches | 80 / 80 |
| Backend code and branch coverage | 100% |

Browser tests run separately from Python coverage measurement
because they interact with the application through a separately
running server.

## Docker Deployment

### Build and run with Docker Compose

For a new Docker environment:

```bash
docker compose up -d --build
```

The configured services include the FastAPI application
and PostgreSQL database.

Do not start a conflicting PostgreSQL container if an existing
database is already running.

### Pull the published image

```bash
docker pull rajaramnpatil/python-orm-calculation-e2e:latest
```

### Run the published application

When reusing the existing PostgreSQL Docker network:

```bash
docker run -d \
  --name fastapi_calculator_e2e_published \
  --network python-orm_app_network \
  --env-file .env \
  -e DB_HOST=postgres_db \
  -e DB_PORT=5432 \
  -p 127.0.0.1:8005:8000 \
  rajaramnpatil/python-orm-calculation-e2e:latest
```

The existing network, database container and valid .env
configuration are prerequisites for this command.

### Verify the published application

```bash
docker ps

docker logs fastapi_calculator_e2e_published

docker inspect fastapi_calculator_e2e_published \
  --format '{{.State.Health.Status}}'

curl http://localhost:8005/health

curl http://localhost:8005/ready
```

The published application is accessible at:

- http://localhost:8005/register
- http://localhost:8005/login
- http://localhost:8005/dashboard
- http://localhost:8005/docs

The published image has been pulled and manually validated
against the existing PostgreSQL database.

## CI/CD Pipeline

The GitHub Actions workflow automates application testing,
container security scanning and Docker Hub deployment.

```mermaid
flowchart TD
    A[GitHub Push or Pull Request] --> B[Start PostgreSQL]
    B --> C[Install Python Dependencies]
    C --> D[Run Unit and Integration Tests]
    D --> E[Enforce 100% Backend Coverage]
    E --> F[Install Playwright Chromium]
    F --> G[Run All 23 Playwright Tests]
    G --> H[Build Docker Image]
    H --> I[Trivy Security Scan]
    I --> J{Main Branch}
    J -->|Yes| K[Publish to Docker Hub]
    J -->|No| L[Complete Validation]
```

Docker Hub deployment proceeds only after successful testing
and the required vulnerability scanning checks.

Docker Hub credentials are managed using GitHub Actions secrets.

The published image supports linux/amd64 and linux/arm64.

## Author

Rajaram Patil

MS in Computer Science  
New Jersey Institute of Technology