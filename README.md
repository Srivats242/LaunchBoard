# LaunchBoard

**[Live demo on Render](https://launchboard-2wk7.onrender.com/)** · [GitHub Pages backup](https://srivats242.github.io/LaunchBoard/)

Try the guest board or sign in for a separate workspace. Use demo data only. The server can reset accounts and tasks when it restarts. The backup saves guest tasks in the current tab.

The free Render service may take about a minute to wake up. Use the backup for immediate access.

Plan a release with a React board. Add tasks, filter by title, edit names and move tasks through Backlog, Active and Done.

## How it works

The Python FastAPI service issues opaque bearer credentials and stores token digests with 24-hour expiration in SQLite. Passwords use Argon2. All task reads, updates and deletions are scoped to the signed-in owner. Guest work stays separate. Use fictional data for demos. Before opening registration to production traffic add request throttling, account recovery, backups and abuse controls. The standalone container uses temporary storage. Compose mounts a volume for the database.

## Run the full service

Open http://localhost:8513 and select Create account. Choose a 3–32 character username using letters, numbers, dash or underscore and a unique 12–128 character demo password. Sign out and back in to check persistence. Explore /api/docs for account and task routes. To change the bundled UI, run `npm ci` and `npm run build` using Node 22.

```sh
docker compose up --build
```

For a standalone Docker service use the included Dockerfile and expose port 7860. The demo has no paid dependencies.

## Verification

The local run passed 181 tests. To repeat with Python 3.11 in an isolated environment, run the following from this folder.

```sh
pip install -r requirements.txt pytest httpx
python -m pytest -q
```

The initial Git history was generated as a single batch with 180 individually committed regression examples. See [case design](tests/README.md).
