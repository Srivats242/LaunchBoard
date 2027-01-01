# LaunchBoard

**[Live demo on Render](https://launchboard-2wk7.onrender.com/)** · [GitHub Pages backup](https://srivats242.github.io/LaunchBoard/) · [Test runs](https://github.com/Srivats242/LaunchBoard/actions/workflows/check.yml) · [Interactive API](https://launchboard-2wk7.onrender.com/api/docs)

LaunchBoard is a personal task board for planning a software release. Try it as a guest without signing in. Each demo account has its own separate board. Guest tasks stay in the current tab and never transfer to an account.

[![The sample board has two tasks in Backlog, one Active and one Done.](media/example.svg)](https://launchboard-2wk7.onrender.com/)

## Try the guest board

**Backlog** holds tasks you plan to do, **Active** holds work in progress and **Done** holds completed work. Use the stage menu on a task to move it between columns. Priority is a separate setting that indicates urgency.

In a fresh guest tab, find **Write release notes** and change its stage to **Done**. Completion moves from **1 of 4** to **2 of 4**. Search for `mobile`. The board shows one matching task and the progress bar still describes all four.

## Optional account demo

1. On Render, select **Create account** and register with a fictional username and a unique demo password. The new workspace starts empty. Add a high-priority task, change its stage to **Active**, then sign out.
2. Your guest tasks reappear. Sign back in to see the saved account task. The server associates each task with the active session.

The [backup](https://srivats242.github.io/LaunchBoard/) is guest-only. Render may take about a minute to wake up, and a restart can erase accounts and tasks. Use fictional data.

## What happens when a task moves?

```mermaid
flowchart LR
  UI[React board] --> Mode{Signed in?}
  Mode -->|No| Tab[Tab session storage]
  Mode -->|Yes| API[FastAPI]
  API --> Auth{Valid session?}
  Auth -->|No| Error[401]
  Auth -->|Yes| Owner[Resolve owner]
  Owner --> DB[(SQLite tasks)]
```

A session token is the temporary credential that identifies the signed-in user. Keep it private. The [React client](src.jsx) sends a complete task on each authenticated edit. [FastAPI](main.py) derives the owner from the bearer token, checks the request fields and updates only a row matching **both** task ID and owner. Sending an owner in the request body fails validation.

### Example request

This section is for developers testing the service directly. The browser handles these requests automatically.

Use the [interactive API](https://launchboard-2wk7.onrender.com/api/docs) to inspect request and response shapes. This example uses a placeholder for a token returned by login. Substitute a task ID from the same account.

```http
PUT /api/tasks/7 HTTP/1.1
Authorization: Bearer <session-token>
Content-Type: application/json

{"title":"Write release notes","priority":"High","stage":"Active"}
```

| Route | Successful result | Boundary to check |
| --- | --- | --- |
| `POST /api/auth/register` | Creates an account and returns a session | Duplicate username returns 409 |
| `POST /api/auth/login` | Returns a new token and normalized name | Invalid credentials return 401 |
| `GET /api/tasks` | Lists the current owner’s tasks | Missing or expired session returns 401 |
| `POST /api/tasks` | Returns the new task and ID with 201 | Empty title or unknown field returns 422 |
| `PUT /api/tasks/{id}` | Returns the updated task with 200 | Missing or inaccessible ID returns 404 |
| `DELETE /api/tasks/{id}` | Returns `{"ok":true}` | A repeat deletion returns 404 |
| `POST /api/logout` | Revokes this session | Reusing the revoked token returns 401 |

### Account and task relationships

One user can own many tasks and have several active sign-ins. Each task belongs to exactly one user. Signing out ends only the current session.

```mermaid
erDiagram
  USERS ||--o{ SESSIONS : authorizes
  USERS ||--o{ TASKS : owns
  USERS {
    text name PK
    text password
  }
  SESSIONS {
    text token PK
    text owner FK
    integer expires
  }
  TASKS {
    integer id PK
    text owner FK
    text title
    text stage
    text priority
  }
```

Passwords use Argon2. The browser keeps the session token in tab storage. SQLite stores its digest with a 24-hour expiration. The [schema notes](schema.md) explain how multiple sessions relate to a single account.

Usernames allow 3–32 letters, digits, hyphens or underscores. Passwords accept 12–128 characters. A task has a title of up to 120 characters, a stage of Backlog, Active or Done and a priority of Low, Normal or High.

## Run and verify

Run `docker compose up --build` and open [localhost:8513](http://localhost:8513/). [Compose](compose.yaml) mounts a database volume. The [standalone container](Dockerfile) serves port 7860 and uses temporary storage. For UI changes, use Node.js 22 and run `npm ci`, then `npm run build`.

**181 tests passed · 99% statement coverage of `main.py`.** The [API tests](test_board.py) create two accounts in a temporary database. They verify that one user cannot list, edit or delete the other’s tasks. They also exercise registration, validation, stage transitions, renaming and logout.

Before using the service for real team data, add durable storage, backups, account recovery, request throttling and abuse controls.

Run the tests from the repository root in a Python 3.11 virtual environment.

```sh
python -m pip install -r requirements.txt pytest httpx coverage
python -m coverage run -m pytest -q
python -m coverage report --include=main.py
```

The coverage figure measures executed statements in `main.py` only. The [test data notes](tests/README.md) explain how the examples were generated. The original history was assembled in one batch, including 180 separate regression case commits.
