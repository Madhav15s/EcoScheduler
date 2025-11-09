import os

CG_ROOT = "/sys/fs/cgroup"
CG_ECO  = f"{CG_ROOT}/ecoscheduler"
CG_FG   = f"{CG_ECO}/foreground"
CG_BG   = f"{CG_ECO}/background"
CG_DEF  = f"{CG_ECO}/deferred"

def _write(path, val):
    with open(path, "w") as f: f.write(str(val))

def _ensure(p):
    os.makedirs(p, exist_ok=True)

def available():
    return os.path.exists(CG_ROOT) and os.path.isfile(f"{CG_ROOT}/cgroup.controllers")

def ensure_layout():
    if not available():
        return False
    for p in (CG_ECO, CG_FG, CG_BG, CG_DEF):
        _ensure(p)
    return True

def move_pid(pid, group="background"):
    cgp = {"foreground": CG_FG, "background": CG_BG, "deferred": CG_DEF}.get(group, CG_BG)
    try:
        _write(f"{cgp}/cgroup.procs", pid)
        return True
    except Exception:
        return False

def set_profile(profile):
    try:
        if profile == "Eco":
            _write(f"{CG_BG}/cpu.weight", 50)
            _write(f"{CG_BG}/cpu.max", "50 100")
            _write(f"{CG_DEF}/cpu.max", "1 100")
        elif profile == "Balanced":
            _write(f"{CG_BG}/cpu.weight", 80)
            _write(f"{CG_BG}/cpu.max", "80 100")
            _write(f"{CG_DEF}/cpu.max", "10 100")
        else:
            _write(f"{CG_BG}/cpu.weight", 100)
            _write(f"{CG_BG}/cpu.max", "max")
            _write(f"{CG_DEF}/cpu.max", "20 100")
    except Exception:
        pass

def freeze_deferred(freeze=True):
    try:
        _write(f"{CG_DEF}/cgroup.freeze", 1 if freeze else 0)
    except Exception:
        pass

def defer_pid(pid):
    if move_pid(pid, "deferred"):
        freeze_deferred(True)

def throttle_pid(pid):
    move_pid(pid, "background")

def run_pid(pid):
    freeze_deferred(False)
    move_pid(pid, "foreground")
