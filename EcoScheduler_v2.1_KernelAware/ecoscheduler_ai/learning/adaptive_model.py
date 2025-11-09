import json, math, os
KEYWORDS = [
    "gcc","clang","ld","rustc","python","python3","java","mvn","gradle","node","npm","yarn","pnpm","go","cargo",
    "ffmpeg","handbrake","aria2c","rsync","syncthing","onedrive","backup",
    "apt","dnf","pacman","pip","msedge","chrome","code","vscode","obs","blender"
]
def sigmoid(x):
    try:
        return 1.0/(1.0+math.exp(-x))
    except OverflowError:
        return 0.0 if x < 0 else 1.0
class OnlinePerceptron:
    def __init__(self, n_feats, lr=0.05):
        self.w = [0.0]*n_feats
        self.b = -1.1
        self.lr = lr
    def predict_proba(self, x):
        z = sum(wi*xi for wi,xi in zip(self.w, x)) + self.b
        return sigmoid(z)
    def update(self, x, y):
        p = self.predict_proba(x)
        g = (p - y)
        for i in range(len(self.w)):
            self.w[i] -= self.lr * g * x[i]
        self.b -= self.lr * g
def save_model(path, w, b):
    try:
        with open(path,"w") as f:
            json.dump({"w": w, "b": b}, f)
    except Exception:
        pass
def load_model(path, n_feats):
    m = OnlinePerceptron(n_feats)
    if os.path.exists(path):
        try:
            with open(path,"r") as f:
                d = json.load(f)
                if isinstance(d.get("w"), list): m.w = list(map(float, d["w"]))
                if isinstance(d.get("b"), (int,float)): m.b = float(d["b"])
        except Exception:
            pass
    return m
def extract_features(proc, ctx):
    cpu = float(proc.get("cpu") or 0.0)
    name = (proc.get("name") or "").lower()
    batt = ctx.get("battery_pct")
    on_batt = 0 if ctx.get("plugged") else 1
    is_fg = 1 if proc.get("is_fg") else 0
    name_heavy = 1 if any(k in name for k in KEYWORDS) else 0
    name_len = min(len(name), 40)/40.0
    is_idle = 1 if ctx.get("mode") == "Idle" else 0
    x = [
        cpu/100.0,
        is_fg,
        (batt/100.0) if (batt is not None) else 0.5,
        on_batt,
        name_heavy,
        name_len,
        is_idle
    ]
    names = ["cpu_norm","is_fg","batt_norm","on_battery","name_heavy","name_len_norm","is_idle_ctx"]
    return x, names
