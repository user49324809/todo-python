from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime
import sqlite3

app = FastAPI()

# CORS (чтобы frontend мог обращаться к backend)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- База данных ---
conn = sqlite3.connect("tasks.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    completed INTEGER DEFAULT 0,
    created_at TEXT
)
""")
conn.commit()

# --- Модели ---
class TaskCreate(BaseModel):
    title: str
    description: str | None = None

class Task(BaseModel):
    id: int
    title: str
    description: str | None
    completed: bool
    created_at: str

# --- API ---

@app.get("/tasks", response_model=list[Task])
def get_tasks():
    rows = cursor.execute("SELECT * FROM tasks").fetchall()
    return [
        {
            "id": r[0],
            "title": r[1],
            "description": r[2],
            "completed": bool(r[3]),
            "created_at": r[4]
        } for r in rows
    ]

@app.post("/tasks", response_model=Task)
def create_task(task: TaskCreate):
    created_at = datetime.utcnow().isoformat()
    cursor.execute(
        "INSERT INTO tasks (title, description, created_at) VALUES (?, ?, ?)",
        (task.title, task.description, created_at)
    )
    conn.commit()
    task_id = cursor.lastrowid

    return {
        "id": task_id,
        "title": task.title,
        "description": task.description,
        "completed": False,
        "created_at": created_at
    }

@app.patch("/tasks/{task_id}")
def toggle_task(task_id: int):
    task = cursor.execute("SELECT completed FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    new_status = 0 if task[0] else 1
    cursor.execute(
        "UPDATE tasks SET completed = ? WHERE id = ?",
        (new_status, task_id)
    )
    conn.commit()
    return {"success": True}

@app.delete("/tasks/{task_id}")
def delete_task(task_id: int):
    cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    return {"success": True}