# Account boundaries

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

The owner comes from the active session. Unknown and inaccessible task IDs both return 404. Expiration uses Unix seconds. Logging out revokes only the current session.
