import streamlit as st
from streamlit_autorefresh import st_autorefresh
import psutil, yaml, json, os, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / 'policy' / 'config.yaml'

st.set_page_config(page_title='EcoScheduler v2.1 — Kernel-Aware Sustainable AI', layout='wide')

def load_cfg():
    try:
        with open(CONFIG_PATH,'r') as f:
            return yaml.safe_load(f) or {}
    except Exception:
        return {}
def save_cfg(c):
    with open(CONFIG_PATH,'w') as f:
        yaml.safe_dump(c, f)
def read_actions(path, max_lines=800):
    rows = []
    try:
        if os.path.exists(path):
            with open(path,'r') as f:
                for line in f.readlines()[-max_lines:]:
                    try: rows.append(json.loads(line))
                    except Exception: continue
    except Exception:
        pass
    return rows
def get_temperature():
    try:
        temps = psutil.sensors_temperatures() or {}
        max_t = None
        for arr in temps.values():
            for e in arr:
                if hasattr(e,'current') and e.current is not None:
                    max_t = e.current if (max_t is None or e.current>max_t) else max_t
        return max_t
    except Exception:
        return None
def summarize_mode(actions):
    for a in reversed(actions):
        if a.get('type')=='mode':
            return a.get('to'), a.get('profile'), a.get('defer_th'), a.get('throttle_th')
    return 'Interactive', None, None, None

cfg = load_cfg()
action_log = cfg.get('action_log','/tmp/es_actions.jsonl')
mode_bridge = cfg.get('mode_bridge','/tmp/es_mode.json')

st_autorefresh(interval=3000, key="es_live_refresh")

st.sidebar.header('Controls')
profile_default = cfg.get('profile','Balanced')
profile = st.sidebar.selectbox('🌿 Mode', ['Eco','Balanced','Performance'],
                               index=['Eco','Balanced','Performance'].index(profile_default))
if st.sidebar.button('Apply Mode'):
    try:
        with open(mode_bridge,'w') as f:
            json.dump({'profile': profile}, f)
        cfg['profile'] = profile
        save_cfg(cfg)
        st.sidebar.success(f'Mode set to {profile}. Daemon will adapt within ~2s.')
    except Exception as e:
        st.sidebar.error(f'Could not write mode: {e}')

st.markdown(
    """
    <style>
      .badge { display:inline-block;padding:6px 12px;border-radius:14px;background:#e6f6ee;color:#0a7d4f;font-weight:700;margin-right:8px; }
      .tile { border-radius:14px;padding:16px;background:#ffffff;box-shadow:0 1px 6px rgba(0,0,0,0.06); }
      .muted { color:#666; }
    </style>
    """, unsafe_allow_html=True
)

cpu_now = psutil.cpu_percent(interval=0.15)
batt = getattr(psutil,'sensors_battery',lambda: None)()
batt_pct = int(batt.percent) if batt else None
plugged = bool(batt.power_plugged) if batt else False

def color_for_cpu(v):
    if v is None: return '#222'
    return '#d32f2f' if v>80 else '#f57c00' if v>50 else '#2e7d32'
def color_for_batt(v, plugged):
    if v is None: return '#222'
    if plugged: return '#2e7d32'
    return '#d32f2f' if v<15 else '#f57c00' if v<40 else '#2e7d32'
def color_for_temp(t):
    if t is None: return '#222'
    return '#d32f2f' if t>85 else '#f57c00' if t>70 else '#2e7d32'

temp_c = None
try: temp_c = get_temperature()
except Exception: temp_c = None

actions = read_actions(action_log)
mode, prof_from_log, dth, tth = summarize_mode(actions)
active_profile = profile or prof_from_log or cfg.get('profile','Balanced')

c1,c2,c3,c4 = st.columns([2,1,1,1])
with c1:
    st.markdown(f"<span class='badge'>Profile: {active_profile}</span> <span class='badge'>System Mode: {mode}</span>", unsafe_allow_html=True)
    st.markdown("<div class='muted'>Kernel-aware eco-scheduler: assigns tasks to foreground/background/deferred cgroups or Windows priorities.</div>", unsafe_allow_html=True)
def metric_card(title, value, suffix='', color='#222'):
    st.markdown(f"<div class='tile'><div style='font-size:13px;color:#777'>{title}</div><div style='font-size:28px;font-weight:800;color:{color}'>{value}{suffix}</div></div>", unsafe_allow_html=True)
with c2: metric_card('CPU', f'{cpu_now:.1f}', '%', color_for_cpu(cpu_now))
with c3: metric_card('Battery', f'{batt_pct if batt_pct is not None else "N/A"}', '%' if batt_pct is not None else '', color_for_batt(batt_pct, plugged))
with c4: metric_card('Max Temp', f'{temp_c:.1f}' if temp_c is not None else 'N/A', '°C' if temp_c is not None else '', color_for_temp(temp_c))

st.markdown('---')

def estimate_energy_saved(actions, horizon=180):
    now = time.time()
    recent = [a for a in actions if a.get('type')=='act' and (now - a.get('t',now)) <= horizon]
    if not recent: return 0
    score = 0.0
    for a in recent:
        act = (a.get('action') or '').upper()
        score += 1.0 if act=='DEFER' else 0.5 if act=='THROTTLE' else 0.0
    return int(max(0, min(100, round(100.0*(score/max(len(recent),1))))))
energy_cols = st.columns([2,3])
with energy_cols[0]:
    est = estimate_energy_saved(actions)
    st.markdown("#### 🌿 Estimated Energy Saved")
    st.progress(est/100.0, text=f"{est}% (last 3 min)")
    st.caption(f"Profile={active_profile} | defer_th={dth if dth is not None else '-'}, throttle_th={tth if tth is not None else '-'}")
with energy_cols[1]:
    st.markdown("#### 🧾 AI Decision Console (last 12)")
    lines = []
    for a in reversed(actions):
        if a.get('type')=='act':
            ts = time.strftime("%H:%M:%S", time.localtime(a.get('t',0)))
            name = a.get('name',''); pid = a.get('pid',''); pdef = a.get('p_defer',''); act = a.get('action','')
            lines.append(f"[{ts}] {name} (pid {pid}) → p_defer={pdef} → {act}")
        if len(lines)>=12: break
    if lines: st.code("\n".join(lines), language='text')
    else: st.info("No recent actions yet. Start the daemon to populate this feed.")

st.markdown('---')
st.markdown("### Processes (live top 20) — quick feedback")
procs = []
for p in psutil.process_iter(attrs=['pid','name','cpu_percent']):
    try: procs.append((float(p.info['cpu_percent'] or 0.0), p.info['pid'], (p.info['name'] or '').lower()))
    except Exception: continue
procs.sort(reverse=True); top = procs[:20]
st.dataframe([{ "CPU%": f"{cpu:.1f}", "PID": pid, "Name": name } for (cpu,pid,name) in top], use_container_width=True, hide_index=True)

with st.expander("Give feedback to improve the AI"):
    if top:
        choice = st.selectbox("Pick a process", [f"{pid} – {name} ({cpu:.1f}%)" for (cpu,pid,name) in top])
        desire = st.selectbox("Should this be deferred?", ["No","Yes"])
        if st.button("Submit feedback"):
            pid = int(choice.split("–")[0].strip())
            sel = next(({"pid": pid, "name": nm, "cpu": cp} for (cp, p, nm) in top if p==pid), None)
            rec = {"t": time.time(), "proc": sel or {"pid": pid, "name": "", "cpu": 0.0},
                   "ctx": {"battery_pct": (int(batt.percent) if batt else None), "plugged": plugged, "mode": mode or "Interactive"},
                   "should_defer": (desire=="Yes")}
            fb_path = cfg.get('feedback_log','/tmp/es_feedback.jsonl')
            try:
                with open(fb_path,'a') as f: f.write(json.dumps(rec)+"\n")
                st.success("Thanks! The daemon will learn from this.")
            except Exception as e:
                st.error(f"Could not write feedback: {e}")
