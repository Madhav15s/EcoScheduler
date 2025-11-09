import os, signal, subprocess, logging
def renice(pid, val, log, dry=False):
    if dry: return
    try: subprocess.run(["renice", str(val), "-p", str(pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e: log.debug(f"renice failed for {pid}: {e}")
def ionice(pid, cls, prio, log, dry=False):
    if dry: return
    try: subprocess.run(["ionice","-c",str(cls),"-n",str(prio),"-p",str(pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e: log.debug(f"ionice failed for {pid}: {e}")
def sigstop(pid, log, dry=False):
    if dry: return
    try: os.kill(pid, signal.SIGSTOP)
    except Exception as e: log.debug(f"SIGSTOP failed for {pid}: {e}")
def sigcont(pid, log, dry=False):
    if dry: return
    try: os.kill(pid, signal.SIGCONT)
    except Exception as e: log.debug(f"SIGCONT failed for {pid}: {e}")
def apply_action(pid, action, log, allow_sigstop=True, dry=False):
    if action == "RUN":
        sigcont(pid, log, dry=dry)
    elif action == "THROTTLE":
        renice(pid, +10, log, dry=dry); ionice(pid, 3, 7, log, dry=dry)
    elif action == "DEFER" and allow_sigstop:
        sigstop(pid, log, dry=dry)
    else:
        renice(pid, +5, log, dry=dry)
