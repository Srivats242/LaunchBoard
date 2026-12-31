import os
import sqlite3
import secrets
import hashlib
import time
from contextlib import closing
from typing import Literal
from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict, field_validator
from pwdlib import PasswordHash

app = FastAPI(title="LaunchBoard", docs_url="/api/docs", redoc_url=None)
passwords = PasswordHash.recommended()
DB = os.getenv("BOARD_DB", "board.sqlite3")


def database():
    with closing(sqlite3.connect(DB, timeout=10)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        with db:
            yield db


def initialize():
    with closing(sqlite3.connect(DB)) as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY, password TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, owner TEXT REFERENCES users(name), expires INTEGER);
        CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT,owner TEXT REFERENCES users(name),title TEXT NOT NULL,stage TEXT NOT NULL,priority TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS task_owner ON tasks(owner,id);
        """)


initialize()


class Credentials(BaseModel):
    name: str = Field(pattern="^[a-zA-Z0-9_-]{3,32}$")
    password: str = Field(min_length=12, max_length=128)


class Task(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=120)
    stage: Literal["Backlog", "Active", "Done"] = "Backlog"
    priority: Literal["Low", "Normal", "High"] = "Normal"

    @field_validator("title")
    @classmethod
    def valid(cls, value):
        if not value.strip() or any(ord(c) < 32 for c in value):
            raise ValueError("Enter a single-line task")
        return value.strip()


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def identity(authorization: str = Header(""), db=Depends(database)):
    if authorization.startswith("Bearer "):
        row = db.execute(
            "SELECT owner,token FROM sessions WHERE token=? AND expires>?",
            (digest(authorization[7:]), time.time()),
        ).fetchone()
        if row:
            return row
    raise HTTPException(401, "Sign in again")


@app.get("/api/health")
def health(db=Depends(database)):
    return {"ready": bool(db.execute("SELECT 1").fetchone())}


@app.post("/api/auth/{action}")
def authenticate(
    action: Literal["login", "register"], info: Credentials, db=Depends(database)
):
    name = info.name.lower()
    if action == "register":
        try:
            db.execute(
                "INSERT INTO users VALUES(?,?)", (name, passwords.hash(info.password))
            )
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Username unavailable")
    else:
        row = db.execute("SELECT password FROM users WHERE name=?", (name,)).fetchone()
        if not row or not passwords.verify(info.password, row[0]):
            raise HTTPException(401, "Invalid login")
    token = secrets.token_urlsafe(32)
    db.execute("DELETE FROM sessions WHERE expires<=?", (time.time(),))
    db.execute(
        "INSERT INTO sessions VALUES(?,?,?)",
        (digest(token), name, int(time.time()) + 86400),
    )
    return {"token": token, "name": name}


@app.post("/api/logout")
def logout(user=Depends(identity), db=Depends(database)):
    db.execute("DELETE FROM sessions WHERE token=?", (user["token"],))
    return {"ok": True}


@app.get("/api/tasks")
def all_tasks(user=Depends(identity), db=Depends(database)):
    return [
        dict(r)
        for r in db.execute(
            "SELECT id,title,stage,priority FROM tasks WHERE owner=? ORDER BY id DESC",
            (user["owner"],),
        )
    ]


@app.post("/api/tasks", status_code=201)
def add(task: Task, user=Depends(identity), db=Depends(database)):
    id = db.execute(
        "INSERT INTO tasks(owner,title,stage,priority) VALUES(?,?,?,?)",
        (user["owner"], task.title, task.stage, task.priority),
    ).lastrowid
    return dict(id=id, **task.model_dump())


@app.put("/api/tasks/{id}")
def edit(id: int, task: Task, user=Depends(identity), db=Depends(database)):
    if not db.execute(
        "UPDATE tasks SET title=?,stage=?,priority=? WHERE id=? AND owner=?",
        (task.title, task.stage, task.priority, id, user["owner"]),
    ).rowcount:
        raise HTTPException(404, "Missing task")
    return dict(id=id, **task.model_dump())


@app.delete("/api/tasks/{id}")
def remove(id: int, user=Depends(identity), db=Depends(database)):
    if not db.execute(
        "DELETE FROM tasks WHERE id=? AND owner=?", (id, user["owner"])
    ).rowcount:
        raise HTTPException(404, "Missing task")
    return {"ok": True}


app.mount("/", StaticFiles(directory="docs", html=True), name="board")
