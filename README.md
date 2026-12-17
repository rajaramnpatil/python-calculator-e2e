# FastAPI Calculator Web Application

## Project Overview

This project builds on the FastAPI backend developed in previous
modules and introduces a web interface for user registration and login.

The application uses JWT authentication, secure password hashing,
client-side validation, PostgreSQL and automated browser testing
with Playwright.

## GitHub and Docker Hub

- GitHub: https://github.com/rajaramnpatil/python-calculator-web
- Docker Hub: https://hub.docker.com/r/rajaramnpatil/python-orm-calculation-web
- CI/CD: https://github.com/rajaramnpatil/python-calculator-web/actions

## Features

### User Authentication

- User registration with username, email and password.
- Email-based login.
- Secure password hashing using bcrypt.
- JWT-based authentication with token expiration.
- Duplicate username and email validation.
- Authenticated user profile retrieval.
- Browser session management and sign-out.

### Frontend

- Responsive registration and login pages.
- HTML, CSS and JavaScript.
- Jinja2 templates.
- Client-side email and password validation.
- Password confirmation.
- User-friendly success and error messages.
- JWT storage using sessionStorage.
- Authenticated API requests using Bearer tokens.

### Calculation Backend

The calculation functionality developed in Modules 11 and 12 is retained:

- Browse, Read, Edit, Add and Delete (BREAD).
- SQLAlchemy polymorphic calculation models.
- Factory design pattern.
- Calculation ownership validation.
- PostgreSQL persistence.

The calculation frontend will be implemented in Module 14.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.14 | Application development |
| FastAPI | REST API and web application |
| Pydantic | Data validation |
| SQLAlchemy | Object-relational mapping |
| PostgreSQL 17 | Database |
| Jinja2 | HTML templates |
| HTML, CSS, JavaScript | Frontend |
| bcrypt | Password hashing |
| PyJWT | JWT authentication |
| pytest | Unit and integration testing |
| Playwright | End-to-end browser testing |
| Docker | Containerization |
| GitHub Actions | CI/CD automation |
| Trivy | Container vulnerability scanning |

## Application Architecture

```mermaid
flowchart TD
    A[Web Browser] --> B[HTML CSS JavaScript]
    B --> C[FastAPI Routes]
    C --> D[Pydantic Validation]
    D --> E[Authentication and Business Logic]
    E --> F[SQLAlchemy ORM]
    F --> G[PostgreSQL]
    E --> H[JWT Authentication]
    H --> B
```

## Project Structure

```text
python-calculator-web/
├── .github/
│   └── workflows/
│       └── test.yml
├── app/
│   ├── auth/
│   │   ├── dependencies.py
│   │   └── tokens.py
│   ├── factories/
│   ├── models/
│   ├── operations/
│   ├── routes/
│   │   ├── users.py
│   │   ├── calculations.py
│   │   └── pages.py
│   ├── schemas/
│   ├── services/
│   ├── static/
│   │   ├── css/
│   │   │   └── styles.css
│   │   └── js/
│   │       ├── auth.js
│   │       ├── register.js
│   │       └── login.js
│   ├── templates/
│   │   ├── base.html
│   │   ├── register.html
│   │   └── login.html
│   ├── config.py
│   ├── database.py
│   └── database_init.py
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── e2e/
│   │   ├── conftest.py
│   │   └── test_authentication_e2e.py
│   └── conftest.py
├── .env.sample
├── Dockerfile
├── docker-compose.yml
├── main.py
├── pytest.ini
├── requirements.txt
└── README.md
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /register | Registration page |
| POST | /register | Register a new user |
| GET | /login | Login page |
| POST | /login | Authenticate using email and return JWT |
| POST | /users/register | Existing registration API |
| POST | /users/login | Existing username-based login API |
| GET | /users/me | Retrieve authenticated user profile |
| GET | /calculations | Browse calculations |
| GET | /calculations/{id} | Read a calculation |
| PUT | /calculations/{id} | Update a calculation |
| POST | /calculations | Create a calculation |
| DELETE | /calculations/{id} | Delete a calculation |
| GET | /health | Application health check |
| GET | /ready | Database readiness check |
| GET | /docs | Swagger API documentation |

## JWT Authentication Workflow

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as FastAPI
    participant D as PostgreSQL

    B->>A: POST /login
    A->>D: Retrieve user
    D-->>A: User and password hash
    A->>A: Verify password using bcrypt
    A-->>B: JWT access token
    B->>A: GET /users/me with Bearer token
    A->>A: Validate JWT
    A-->>B: Authenticated user profile
    B->>B: Store JWT in sessionStorage
```

The JWT is stored only after successful authentication and
verification of the user profile.

Signing out removes the JWT from browser sessionStorage.
The server-issued token remains valid until its expiration.

## Local Installation

### Clone the repository

```bash
git clone https://github.com/rajaramnpatil/python-calculator-web.git
cd python-calculator-web
```

### Create a virtual environment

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

If an .env file does not already exist, create it from the sample:

```bash
cp .env.sample .env
```

Configure the database and application settings:

```env
APP_NAME="FastAPI Calculator Web Application"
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
```

Generate a secure random JWT signing key:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Save the generated key in the local .env file.

Never commit the .env file or JWT signing key to GitHub.

### Start PostgreSQL

For a fresh Docker Compose environment:

```bash
docker compose up -d db
```

If PostgreSQL is already running from a previous module,
reuse the existing container and database configuration.

### Initialize the database

```bash
python -c "from app.database_init import initialize_database; initialize_database()"
```

### Start the application

```bash
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8002
```

## Access the Application

| Page | URL |
|---|---|
| Registration | http://127.0.0.1:8002/register |
| Login | http://127.0.0.1:8002/login |
| Swagger UI | http://127.0.0.1:8002/docs |
| ReDoc | http://127.0.0.1:8002/redoc |
| Health | http://127.0.0.1:8002/health |
| Readiness | http://127.0.0.1:8002/ready |

## Manual Testing

1. Open the registration page.
2. Enter valid user information and register.
3. Confirm the registration success message.
4. Test an invalid email, short password and mismatched passwords.
5. Open the login page.
6. Log in using the registered email and password.
7. Verify the authenticated user profile.
8. Refresh the page to verify session restoration.
9. Sign out.
10. Attempt login with an incorrect password and verify the error.

## Automated Testing

### Unit and Integration Tests

```bash
python -m pytest
```

Run individual test suites:

```bash
python -m pytest tests/unit --no-cov
python -m pytest tests/integration --no-cov
```

The full backend test suite enforces 100% statement and branch
coverage through pytest-cov.

Coverage reports are available in:

- htmlcov/index.html
- coverage.xml

### Playwright End-to-End Testing

Install the Chromium browser:

```bash
python -m playwright install chromium
```

Start a dedicated PostgreSQL container for browser testing:

```bash
docker run -d --rm \
  --name module13_e2e_postgres \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=e2e_test_password \
  -e POSTGRES_DB=FastAPI_e2e \
  -p 127.0.0.1:5434:5432 \
  postgres:17-bookworm
```

Verify database readiness:

```bash
docker exec module13_e2e_postgres \
  pg_isready -U postgres -d FastAPI_e2e
```

Run the browser tests:

```bash
python -m pytest tests/e2e -v --no-cov
```

The Playwright test fixtures automatically start and stop
a FastAPI server, launch Chromium and create isolated
browser sessions.

A separate test database prevents browser tests from
modifying existing application data.

### Playwright Test Scenarios

| Scenario | Expected Result |
|---|---|
| Valid registration | HTTP 201 and success message |
| Short password | Client-side validation error |
| Invalid email | Client-side validation error |
| Password mismatch | Client-side validation error |
| Duplicate registration | HTTP 409 and error message |
| Valid login | JWT stored and authenticated profile displayed |
| Incorrect password | HTTP 401 and invalid credentials message |
| Empty login password | Client-side validation error |

The successful login test also verifies session restoration
and sign-out.

### Test Results

| Test Suite | Result |
|---|---|
| Unit and integration tests | 659 passed |
| Playwright E2E tests | 8 passed |
| Total tests | 667 passed |
| Backend code and branch coverage | 100% |

Browser tests are executed separately because they interact
with the application through an independently running server.

Screenshots and server logs are generated in:

```text
test-results/e2e/
```

Stop the temporary database after testing:

```bash
docker stop module13_e2e_postgres
```

## Docker Deployment

### Build and run locally

For a fresh Docker Compose environment:

```bash
docker compose up -d --build
```

Avoid starting a second database container if an existing
PostgreSQL instance is already being reused.

### Pull the published image

```bash
docker pull rajaramnpatil/python-orm-calculation-web:latest
```

### Run the published image

Using the existing PostgreSQL Docker network:

```bash
docker run -d \
  --name fastapi_calculator_web_published \
  --network python-orm_app_network \
  --env-file .env \
  -e DB_HOST=postgres_db \
  -e DB_PORT=5432 \
  -p 127.0.0.1:8003:8000 \
  rajaramnpatil/python-orm-calculation-web:latest
```

The Docker network, PostgreSQL container and valid environment
configuration must already exist.

Access the published application:

- Registration: http://localhost:8003/register
- Login: http://localhost:8003/login
- Swagger: http://localhost:8003/docs

### Verify container health

```bash
docker ps
docker logs fastapi_calculator_web_published

curl http://localhost:8003/health
curl http://localhost:8003/ready
```

## CI/CD Pipeline

GitHub Actions automatically executes the testing, security
scanning and deployment workflow on configured pushes and
pull requests to the main branch.

```mermaid
flowchart TD
    A[GitHub Push or Pull Request] --> B[PostgreSQL Service]
    B --> C[Install Dependencies]
    C --> D[Unit and Integration Tests]
    D --> E[100% Coverage Gate]
    E --> F[Install Playwright Chromium]
    F --> G[Run Playwright E2E Tests]
    G --> H[Docker Build]
    H --> I[Trivy Security Scan]
    I --> J{Main Branch}
    J -->|Yes| K[Push Image to Docker Hub]
    J -->|No| L[Complete Validation]
```

Deployment occurs only after successful testing and
security scanning.

The published Docker image supports:

- linux/amd64
- linux/arm64

Test reports, coverage reports and Playwright screenshots
are available as GitHub Actions artifacts.

## Security Features

- Secure bcrypt password hashing.
- Signed JWT access tokens with expiration.
- Pydantic request and response validation.
- Client-side input validation.
- Protected calculation endpoints.
- User ownership authorization.
- Password hashes excluded from API responses.
- Environment-based secret management.
- Isolated browser test database.
- Automated Trivy container security scanning.

For production deployment, use HTTPS and appropriately
managed application secrets.

## Author

Rajaram Patil

MS in Computer Science  
New Jersey Institute of Technology