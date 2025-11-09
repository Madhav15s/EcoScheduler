import ctypes, logging

ABOVE_NORMAL_PRIORITY_CLASS = 0x00008000
BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
HIGH_PRIORITY_CLASS = 0x00000080
IDLE_PRIORITY_CLASS = 0x00000040
NORMAL_PRIORITY_CLASS = 0x00000020

SetPriorityClass = ctypes.windll.kernel32.SetPriorityClass
OpenProcess = ctypes.windll.kernel32.OpenProcess
CloseHandle = ctypes.windll.kernel32.CloseHandle
PROCESS_SET_INFORMATION = 0x0200

def set_priority(pid, klass, log):
    try:
        handle = OpenProcess(PROCESS_SET_INFORMATION, False, pid)
        if handle:
            SetPriorityClass(handle, klass)
            CloseHandle(handle)
    except Exception as e:
        log.debug(f"SetPriorityClass failed for {pid}: {e}")

def apply_action(pid, action, log, allow_sigstop=True, dry=False):
    if action == "RUN":
        set_priority(pid, NORMAL_PRIORITY_CLASS, log)
    elif action == "THROTTLE":
        set_priority(pid, BELOW_NORMAL_PRIORITY_CLASS, log)
    elif action == "DEFER":
        set_priority(pid, IDLE_PRIORITY_CLASS, log)
    else:
        set_priority(pid, BELOW_NORMAL_PRIORITY_CLASS, log)
