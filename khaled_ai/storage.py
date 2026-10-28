import sqlite3
from datetime import datetime, timezone
from .config import DATA_DIR
DB_PATH = DATA_DIR / "khaled_ai.sqlite3"

class Storage:
    def __init__(self, path=DB_PATH):
        self.path=path
        with self.connect() as c:
            c.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, created_at TEXT NOT NULL, kind TEXT NOT NULL, message TEXT NOT NULL)")
            c.execute("CREATE TABLE IF NOT EXISTS projects (id INTEGER PRIMARY KEY, name TEXT NOT NULL, path TEXT NOT NULL, created_at TEXT NOT NULL)")
    def connect(self):
        return sqlite3.connect(self.path)
    def log(self, kind, message):
        with self.connect() as c:
            c.execute("INSERT INTO events(created_at,kind,message) VALUES(?,?,?)", (datetime.now(timezone.utc).isoformat(),kind,str(message)[:4000]))
    def recent(self, limit=50):
        with self.connect() as c:
            return c.execute("SELECT created_at,kind,message FROM events ORDER BY id DESC LIMIT ?",(limit,)).fetchall()
    def add_project(self,name,path):
        with self.connect() as c:
            c.execute("INSERT INTO projects(name,path,created_at) VALUES(?,?,?)",(name,str(path),datetime.now(timezone.utc).isoformat()))
