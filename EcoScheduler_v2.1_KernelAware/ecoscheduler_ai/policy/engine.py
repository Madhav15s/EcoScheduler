import json, os
MODE_DEFAULTS = {
    "Eco":        {"defer_threshold": 0.45, "throttle_threshold": 0.25},
    "Balanced":   {"defer_threshold": 0.65, "throttle_threshold": 0.45},
    "Performance":{"defer_threshold": 0.85, "throttle_threshold": 0.70},
}
def load_mode_bridge(path, fallback="Balanced"):
    try:
        if os.path.exists(path):
            with open(path,"r") as f:
                j = json.load(f)
                val = j.get("profile")
                if val in MODE_DEFAULTS:
                    return val
    except Exception:
        pass
    return fallback
def thresholds_for(mode, base_defer, base_throttle):
    d = MODE_DEFAULTS.get(mode, MODE_DEFAULTS["Balanced"])
    defer = 0.5*d["defer_threshold"] + 0.5*base_defer
    thrott = 0.5*d["throttle_threshold"] + 0.5*base_throttle
    return max(0.05, min(0.95, defer)), max(0.05, min(0.95, thrott))
