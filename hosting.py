import os, uuid, subprocess, shutil
from pathlib import Path
from database import add_project, get_project, update_project
ROOT = Path(os.getenv("PROJECT_ROOT", "data/users")).resolve()
IMAGE = os.getenv("PYTHON_IMAGE", "python:3.12-slim")
MAX_FILE_MB = int(os.getenv("MAX_FILE_MB", "10"))
def _run(args, timeout=90):
    p=subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    if p.returncode: raise RuntimeError((p.stderr or p.stdout or "Docker command failed")[-1800:])
    return p.stdout.strip()
def upload_project_file(uid, pid, filename, raw, create=False):
    if len(raw) > MAX_FILE_MB*1024*1024: raise ValueError(f"File max {MAX_FILE_MB} MB.")
    if Path(filename).name != filename or filename.startswith("."): raise ValueError("Invalid filename.")
    if create:
        pid=uuid.uuid4().hex[:8]
        folder=ROOT/str(uid)/pid
        folder.mkdir(parents=True, exist_ok=False)
        (folder/"main.py").write_bytes(raw)
        (folder/"requirements.txt").write_text("", encoding="utf-8")
        add_project(pid,str(uid),filename,str(folder))
        return pid
    p=get_project(str(uid),pid)
    if not p: raise ValueError("Project not found")
    if filename not in ("requirements.txt",): raise ValueError("Only requirements.txt accepted here.")
    Path(p["folder"],filename).write_bytes(raw)
    return pid
def _p(uid,pid):
    p=get_project(str(uid),pid)
    if not p: raise ValueError("Project not found")
    return p
def start_project(uid,pid):
    p=_p(uid,pid); folder=Path(p["folder"])
    if not (folder/"main.py").exists(): raise ValueError("main.py missing")
    if p.get("container"):
        try: _run(["docker","rm","-f",p["container"]],timeout=30)
        except Exception: pass
    name="kg-"+str(uid)+"-"+pid
    _run(["docker","build","--pull","-t",name,str(folder)],timeout=600)
    _run(["docker","run","-d","--name",name,"--restart","unless-stopped",
          "--memory","256m","--cpus","0.50","--pids-limit","64",
          "--security-opt","no-new-privileges:true","--cap-drop","ALL",
          "--read-only","--tmpfs","/tmp:rw,noexec,nosuid,size=32m",
          "-v",f"{folder}:/app:ro",name],timeout=90)
    update_project(pid,container=name,status="running")
    return f"✅ {p['name']} started.\nContainer: <code>{name}</code>"
def stop_project(uid,pid):
    p=_p(uid,pid)
    if p.get("container"):
        try: _run(["docker","stop",p["container"]],timeout=45)
        except Exception: pass
    update_project(pid,status="stopped")
    return f"⏹ {p['name']} stopped."
def restart_project(uid,pid):
    stop_project(uid,pid)
    return start_project(uid,pid)
def project_status(uid,pid):
    p=_p(uid,pid)
    if not p.get("container"): return "Status: not started"
    try: out=_run(["docker","inspect","-f","{{.State.Status}}",p["container"]],timeout=20)
    except Exception: out="not found"
    update_project(pid,status="running" if out=="running" else "stopped")
    return f"📊 {p['name']}: {out}"
def project_logs(uid,pid):
    p=_p(uid,pid)
    if not p.get("container"): return "No container logs."
    try: return _run(["docker","logs","--tail","80",p["container"]],timeout=20) or "(no logs)"
    except Exception as e: return str(e)
def project_resources(uid,pid):
    p=_p(uid,pid)
    if not p.get("container"): return "Not running."
    try: return _run(["docker","stats","--no-stream","--format","CPU: {{.CPUPerc}} | RAM: {{.MemUsage}}",p["container"]],timeout=20)
    except Exception as e: return str(e)
