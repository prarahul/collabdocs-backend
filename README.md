
# CollabDocs Backend

### Collaborative Document Management & Version Control API

![Python](https://img.shields.io/badge/Python-3.12-blue)
![Django](https://img.shields.io/badge/Django-6.1-green)
![DRF](https://img.shields.io/badge/REST_Framework-3.18-red)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue)
![Docker](https://img.shields.io/badge/Docker-Enabled-blue)
![API](https://img.shields.io/badge/API-REST-orange)
![Status](https://img.shields.io/badge/Status-In_Development-yellow)

## Overview

CollabDocs is a collaborative document management backend designed to support workspace-based collaboration, document lifecycle management, automatic version control, membership management and audit tracking.

The application follows a modular, service-oriented architecture using Django REST Framework and PostgreSQL, with an emphasis on data integrity, transactional consistency, relational database design, maintainability and efficient database operations.

## Key Features

### User and Workspace Management

- UUID-based user identification.
- Unique email and phone number validation.
- Workspace creation and retrieval.
- Automatic workspace owner membership.
- Admin, Editor and Viewer role definitions.
- Duplicate membership prevention.
- Workspace-level statistics and aggregation.

### Document Management

- Document creation and retrieval.
- Document updates.
- Document lifecycle management:
  - Draft
  - Published
  - Archived
- Workspace-based document organization.
- Workspace membership and role validation during document creation and updates.

### Automatic Document Versioning

- Automatic creation of the initial document version.
- New version snapshots after successful document updates.
- Preservation of historical document content.
- Sequential version numbering.
- Contributor tracking.
- Transactional document and version creation.
- PostgreSQL row-level locking using `select_for_update()`.
- Database-level version uniqueness constraints.

### Advanced Search and Filtering

- Workspace-based filtering.
- Document status filtering.
- Tag-based filtering implementation.
- Case-insensitive title and content search.
- Combined query conditions using Django Q objects.
- Duplicate result prevention using `distinct()`.

### Audit Logging

- Automatic audit record generation.
- Django `post_save` signals.
- Document creation and update tracking.
- Actor and object identification.
- Timestamp-based activity records.

### Database Integrity

- UUID primary keys.
- Foreign key relationships.
- Many-to-many relationships.
- Database uniqueness constraints.
- Atomic transactions.
- Explicit cascade and SET_NULL deletion behavior.
- Custom serializer validation.
- Centralized exception handling.

## Technology Stack

| Category | Technology |
|----------|------------|
| Programming Language | Python 3.12 |
| Backend Framework | Django 6.1 |
| API Framework | Django REST Framework |
| Database | PostgreSQL 16 |
| Database Driver | Psycopg 3 |
| ORM | Django ORM |
| Filtering | Django Filter |
| Containerization | Docker |
| Container Orchestration | Docker Compose |
| Configuration | Python Dotenv |
| Version Control | Git and GitHub |
| API Testing | PowerShell / Postman |

## System Architecture

```mermaid
flowchart TD
    A[Client / Postman] --> B[Django REST Framework]
    B --> C[URL Router]
    C --> D[ViewSets]
    D --> E[Serializers and Validation]
    E --> F[Service Layer]
    F --> G[Django ORM]
    G --> H[(PostgreSQL)]
    G --> I[Document Versioning]
    G --> J[Django Signals]
    I --> H
    J --> K[Audit Logs]
    K --> H
```

### Architectural Layers

| Layer | Responsibility |
|-------|----------------|
| Routing | REST API endpoint registration |
| ViewSets | HTTP request and response handling |
| Serializers | Data validation and representation |
| Services | Business logic and transactional operations |
| Models | Database schema and relationships |
| Signals | Automatic document audit logging |
| Exceptions | Consistent API error responses |
| Database | Persistent relational data storage |

## Database Design

The backend consists of eight primary database models.

| Model | Responsibility |
|-------|----------------|
| User | User identity and contact information |
| Workspace | Collaborative workspace management |
| WorkspaceMember | Workspace membership and roles |
| Document | Document content and lifecycle |
| DocumentVersion | Historical document snapshots |
| Comment | Comments and threaded replies |
| Tag | Document categorization |
| AuditLog | Document activity tracking |

All eight primary models use UUID-based primary keys.

## Entity Relationship Diagram

```mermaid
erDiagram
    USER ||--o{ WORKSPACE : owns
    USER ||--o{ WORKSPACE_MEMBER : joins
    WORKSPACE ||--o{ WORKSPACE_MEMBER : contains
    WORKSPACE ||--o{ DOCUMENT : manages
    USER o|--o{ DOCUMENT : creates
    DOCUMENT ||--o{ DOCUMENT_VERSION : maintains
    USER o|--o{ DOCUMENT_VERSION : saves
    DOCUMENT ||--o{ COMMENT : contains
    USER o|--o{ COMMENT : writes
    COMMENT o|--o{ COMMENT : replies
    DOCUMENT }o--o{ TAG : categorized_by
    USER o|--o{ AUDIT_LOG : associated_with
```

## Workspace Roles

| Role | Intended Responsibilities |
|------|---------------------------|
| Admin | Workspace and membership administration |
| Editor | Document creation and modification |
| Viewer | Document access and participation in discussions |

Document creation and update operations currently validate
workspace membership and editor/admin roles.

Full authentication and request-level authorization are
under development.

## Document Versioning Workflow

```mermaid
flowchart TD
    A[Document Update Request] --> B[Serializer Validation]
    B --> C[Start Atomic Transaction]
    C --> D[Acquire Document Row Lock]
    D --> E[Validate Workspace and Role]
    E --> F[Calculate Next Version Number]
    F --> G[Update Document]
    G --> H[Generate Audit Log]
    H --> I[Create Version Snapshot]
    I --> J{Operation Successful?}
    J -->|Yes| K[Commit Transaction]
    J -->|No| L[Rollback Transaction]
    K --> M[Return API Response]
```

Document updates and version snapshots are implemented
within atomic database transactions.

Row-level locking and database constraints are used to
protect version numbering during concurrent operations.

Dedicated concurrency and rollback tests are planned.

## API Endpoints

Base URL:

```text
http://127.0.0.1:8000/api/
```

### Users

| Method | Endpoint | Status |
|--------|----------|--------|
| POST | `/api/users/` | Implemented |
| GET | `/api/users/{id}/` | Implemented |

### Workspaces

| Method | Endpoint | Status |
|--------|----------|--------|
| POST | `/api/workspaces/` | Implemented |
| GET | `/api/workspaces/{id}/` | Implemented |
| POST | `/api/workspaces/{id}/members/` | Implemented |
| GET | `/api/workspaces/{id}/members/` | Implemented |
| GET | `/api/workspaces/{id}/summary/` | Implemented |

### Documents

| Method | Endpoint | Status |
|--------|----------|--------|
| POST | `/api/documents/` | Implemented |
| PUT | `/api/documents/{id}/` | Implemented |
| GET | `/api/documents/` | Implemented |
| GET | `/api/documents/{id}/versions/` | Implemented |
| GET | `/api/documents/{id}/stats/` | Implemented |
| POST | `/api/documents/{id}/tags/` | Implemented |

An additional document detail endpoint is exposed by
the Document ViewSet.

### Comments

| Method | Endpoint | Status |
|--------|----------|--------|
| POST | `/api/comments/` | Planned |
| GET | `/api/comments/?document={id}` | Planned |

### Tags

| Method | Endpoint | Status |
|--------|----------|--------|
| POST | `/api/tags/` | Planned |

### Audit Logs

| Method | Endpoint | Status |
|--------|----------|--------|
| GET | `/api/audit-logs/` | Planned |

## API Request Examples

### Create User

```http
POST /api/users/
Content-Type: application/json
```

```json
{
    "first_name": "Demo",
    "last_name": "User",
    "email": "demo@example.com",
    "phone": "9876543210"
}
```

### Create Workspace

```http
POST /api/workspaces/
Content-Type: application/json
```

```json
{
    "name": "Engineering Workspace",
    "owner": "<user-uuid>"
}
```

Workspace creation automatically creates an admin
membership for the owner.

### Add Workspace Member

```http
POST /api/workspaces/{id}/members/
Content-Type: application/json
```

```json
{
    "user": "<user-uuid>",
    "role": "editor"
}
```

### Create Document

```http
POST /api/documents/
Content-Type: application/json
```

```json
{
    "title": "System Architecture",
    "content": "Initial system architecture documentation.",
    "workspace": "<workspace-uuid>",
    "created_by": "<user-uuid>",
    "status": "draft"
}
```

Document creation automatically generates version 1
and a corresponding audit record.

### Update Document

```http
PUT /api/documents/{id}/
Content-Type: application/json
```

```json
{
    "title": "System Architecture",
    "content": "Updated backend architecture documentation.",
    "status": "published",
    "saved_by": "<editor-uuid>"
}
```

A successful update creates a new version snapshot
while preserving previous document versions.

### Filter and Search Documents

```http
GET /api/documents/?workspace=<workspace-uuid>
```

```http
GET /api/documents/?status=published
```

```http
GET /api/documents/?search=architecture
```

```http
GET /api/documents/?tag=backend
```

Multiple filters can be combined.

### Workspace Summary

```http
GET /api/workspaces/{id}/summary/
```

Example response:

```json
{
    "workspace_id": "<workspace-uuid>",
    "workspace_name": "Engineering Workspace",
    "document_count": 1,
    "member_count": 2,
    "total_comments": 0
}
```

### Document Statistics

```http
GET /api/documents/{id}/stats/
```

Expected response structure:

```json
{
    "document_id": "<document-uuid>",
    "title": "System Architecture",
    "version_count": 2,
    "comment_count": 0,
    "contributor_count": 2
}
```

Contributor count represents distinct users who saved
document versions.

## Error Handling

The backend implements centralized API exception handling
with consistent structured error responses.

### Validation Error

HTTP 400 Bad Request

```json
{
    "error": {
        "status": 400,
        "message": "Request validation failed.",
        "details": {
            "status": "Invalid document status."
        }
    }
}
```

### Duplicate Workspace Membership

HTTP 409 Conflict

```json
{
    "error": {
        "status": 409,
        "message": "This user is already a workspace member.",
        "details": {
            "detail": "This user is already a workspace member."
        }
    }
}
```

### Supported HTTP Status Codes

| Code | Description |
|------|-------------|
| 200 | Successful request |
| 201 | Resource created |
| 400 | Invalid request or validation failure |
| 404 | Resource not found |
| 405 | Method not allowed |
| 409 | Resource conflict |

## ORM Optimization

The project uses advanced Django ORM techniques
to improve query efficiency and maintain data integrity.

- `select_related()` for foreign key relationships.
- `prefetch_related()` for many-to-many relationships.
- `annotate()` for computed queryset fields.
- `aggregate()` for summary statistics.
- `Count()` for relational aggregation.
- `Q()` objects for combined search conditions.
- `icontains` for case-insensitive substring search.
- `values_list()` for efficient identifier retrieval.
- `distinct()` for duplicate prevention.
- `select_for_update()` for row-level locking.
- `transaction.atomic()` for transactional consistency.

## Project Structure

```text
collabdocs-backend/
│
├── config/
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── collabdocs/
│   ├── migrations/
│   │   ├── __init__.py
│   │   └── 0001_initial.py
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── models.py
│   ├── serializers.py
│   ├── services.py
│   ├── views.py
│   ├── urls.py
│   ├── signals.py
│   ├── exceptions.py
│   └── tests.py
│
├── .env.example
├── .gitignore
├── .dockerignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── manage.py
└── README.md
```

## Installation and Setup

### Prerequisites

- Git
- Docker Desktop or Docker Engine
- Docker Compose

### 1. Clone the Repository

```bash
git clone https://github.com/prarahul/collabdocs-backend.git
cd collabdocs-backend
```

### 2. Configure Environment Variables

Create a local `.env` file from `.env.example`.

Linux/macOS:

```bash
cp .env.example .env
```

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Configure the following environment variables:

```env
DJANGO_SECRET_KEY=replace-with-a-generated-secret-key
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=collabdocs_db
DB_USER=collabdocs_user
DB_PASSWORD=replace-with-a-secure-password
DB_HOST=127.0.0.1
DB_PORT=5434
```

Docker Compose overrides the database host and port
for internal container communication.

Never commit the actual `.env` file to GitHub.

### 3. Build and Start Containers

```bash
docker compose up -d --build
```

### 4. Verify Container Status

```bash
docker compose ps
```

### 5. Apply Database Migrations

```bash
docker compose exec web python manage.py migrate
```

### 6. Run Django System Checks

```bash
docker compose exec web python manage.py check
```

### 7. Access the API

```text
http://127.0.0.1:8000/api/
```

Django Admin:

```text
http://127.0.0.1:8000/admin/
```

## Docker Infrastructure

```mermaid
flowchart LR
    A[Local Client] -->|Port 8000| B[Django Backend Container]
    B -->|Internal Port 5432| C[(PostgreSQL Container)]
    C --> D[(Persistent Docker Volume)]
```

| Service | Container | Host Port |
|---------|-----------|-----------|
| Django Backend | collabdocs-backend | 8000 |
| PostgreSQL | collabdocs-postgres | 5434 |

The PostgreSQL database uses a persistent Docker volume
to preserve data across container restarts.

## Development Commands

View backend logs:

```bash
docker compose logs -f web
```

Restart backend:

```bash
docker compose restart web
```

Create migrations:

```bash
docker compose exec web python manage.py makemigrations
```

Apply migrations:

```bash
docker compose exec web python manage.py migrate
```

Open Django shell:

```bash
docker compose exec web python manage.py shell
```

Access PostgreSQL:

```bash
docker exec -it collabdocs-postgres psql -U collabdocs_user -d collabdocs_db
```

Stop containers:

```bash
docker compose down
```

## Testing and Validation

The following functionality has been manually verified:

- User creation and retrieval.
- Workspace creation.
- Automatic owner membership.
- Workspace member creation and retrieval.
- Duplicate membership conflict handling.
- Document creation.
- Automatic initial version creation.
- Document updates by an editor.
- Historical document snapshot preservation.
- Workspace filtering.
- Document status filtering.
- Title and content search.
- Workspace aggregation.
- Automatic audit record generation.
- PostgreSQL version persistence.
- Invalid document status handling.
- Django system checks.
- Migration consistency.

Automated integration, concurrency and rollback
testing are part of the remaining development roadmap.

## Development Progress

| Component | Progress |
|-----------|----------|
| Database Models | 8/8 |
| Serializers | 11/11 |
| Core Service Functions | 5/5 |
| Required API Endpoints | 13/17 |
| Manually Verified Endpoints | 11/17 |
| Docker Infrastructure | Completed |
| PostgreSQL Integration | Completed |
| Automatic Versioning | Verified |
| Audit Signal | Verified |

## Development Roadmap

### Core Backend

- [x] Django project configuration
- [x] PostgreSQL integration
- [x] Docker containerization
- [x] UUID-based database models
- [x] Database migrations
- [x] Serializer validation
- [x] User management
- [x] Workspace management
- [x] Membership management
- [x] Document management
- [x] Automatic document versioning
- [x] Search and filtering
- [x] ORM aggregation
- [x] Transactional service layer
- [x] Centralized exception handling
- [x] Automatic audit logging
- [ ] Document statistics integration test
- [ ] Threaded comment endpoints
- [ ] Tag creation endpoint
- [ ] Tag assignment integration testing
- [ ] Audit log retrieval and date filtering
- [ ] Request logging middleware
- [ ] Authentication and authorization
- [ ] Automated API tests
- [ ] Transaction rollback tests
- [ ] Concurrent document update tests
- [ ] Postman collection
- [ ] Demonstration video

## Security Considerations

- Environment-based credential management.
- Database-level integrity constraints.
- Input validation through serializers.
- Workspace membership validation for document writes.
- Transactional consistency for document versioning.
- Localhost-bound development services.

The current implementation accepts user identifiers in
request payloads and does not yet enforce authenticated
request identities across all endpoints.

Audit records currently associate document changes with
the original document creator, while version records
identify the user who saved each version.

This project is currently intended for development and
educational purposes, not production deployment.

## Future Enhancements

- JWT-based authentication.
- Comprehensive role-based access control.
- OpenAPI and Swagger documentation.
- Redis caching.
- WebSocket-based real-time collaboration.
- Document version restoration.
- Soft deletion and recovery.
- Rate limiting.
- CI/CD using GitHub Actions.
- Cloud deployment.

## Engineering Concepts Demonstrated

- REST API design
- Backend system architecture
- Relational database modeling
- Object-relational mapping
- Service-oriented application design
- Database transactions
- Concurrency control
- Document version control
- Data integrity and validation
- Query optimization
- Database aggregation
- Event-driven audit logging
- Containerized application development

## Author

**Rahul Kumar**

Integrated B.Tech in Computer Science and Engineering
and M.Tech in Artificial Intelligence

Rajiv Gandhi Institute of Petroleum Technology (RGIPT)

GitHub: [prarahul](https://github.com/prarahul)

## Project Status

Actively under development.
