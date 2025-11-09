import time, json, os, psutil
def log_energy(path):
    rec = {"t": time.time(), "cpu": psutil.cpu_percent(interval=None)}
    try:
        with open(path,"a") as f:
            f.write(json.dumps(rec)+"\n")
    except Exception:
        pass
