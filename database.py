import sqlite3, os
DB = os.getenv("DB_PATH", "data/hosting.db")
def conn():
    os.makedirs(os.path.dirname(DB) or ".", exist_ok=True)
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init_db():
    with conn() as c:
        c.execute("CREATE TABLE IF NOT EXISTS users (user_id TEXT PRIMARY KEY, username TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)")
        c.execute("""CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY, user_id TEXT NOT NULL, name TEXT NOT NULL,
            folder TEXT NOT NULL, container TEXT, status TEXT DEFAULT 'stopped',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP)""")
def add_user(uid, username):
    with conn() as c: c.execute("INSERT OR IGNORE INTO users(user_id,username) VALUES(?,?)",(uid,username))
def add_project(pid,uid,name,folder):
    with conn() as c: c.execute("INSERT INTO projects(id,user_id,name,folder) VALUES(?,?,?,?)",(pid,uid,name,folder))
def list_projects(uid):
    with conn() as c: return [dict(x) for x in c.execute("SELECT * FROM projects WHERE user_id=? ORDER BY created_at DESC",(uid,))]
def get_project(uid,pid):
    with conn() as c:
        x=c.execute("SELECT * FROM projects WHERE user_id=? AND id=?",(uid,pid)).fetchone()
        return dict(x) if x else None
def update_project(pid, **kw):
    if not kw: return
    keys=list(kw)
    with conn() as c: c.execute("UPDATE projects SET "+",".join(k+"=?" for k in keys)+" WHERE id=?",[*[kw[k] for k in keys],pid])
