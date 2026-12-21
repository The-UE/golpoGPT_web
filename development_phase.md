# GolpoGPT Web — Development Phases

## Phase 1 — Backend Foundation & Inference API

- Implement core configuration and logging.
- Build model loading and initialization.
- Develop inference and generation services.
- Define Pydantic request and response schemas.
- Create FastAPI endpoints for model information and text generation.
- Support `return_token_probs=True` and token-level probability output.

## Phase 2 — Database Architecture

- Configure SQLAlchemy with SQLite.
- Implement database connection and session management.
- Create database models: `User`, `Conversation`, and `Message`.
- Implement CRUD operations for database interactions.

## Phase 3 — Authentication & Conversation Management API

- Implement password hashing using Argon2.
- Implement JWT-based authentication.
- Create authentication dependencies and access control.
- Develop registration, login, and logout endpoints.
- Develop endpoints for creating, retrieving, and deleting conversations.
- Ensure users can access only their own conversations.

## Phase 4 — Streamlit Frontend Development

- Implement frontend API communication and authentication services.
- Build reusable UI components:
  - Chat interface
  - Generation settings
  - Story display
  - Token probability visualizer
- Develop application pages:
  - Login
  - Registration
  - Chat
  - Conversation history
  - Settings
- Integrate the Streamlit frontend with the FastAPI backend.

## Phase 5 — Testing, Documentation & Docker Deployment

- Implement backend unit and integration tests.
- Test model inference, API endpoints, authentication, and database operations.
- Document the project architecture, API endpoints, and setup instructions.
- Finalize the README and environment configuration.
- Verify Dockerfiles and Docker Compose configuration, including volumes, networking, and healthchecks.
- Perform end-to-end testing:

```bash
docker compose up --build