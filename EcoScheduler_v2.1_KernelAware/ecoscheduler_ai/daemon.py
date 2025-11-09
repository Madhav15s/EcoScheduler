import psutil, time, json, os, logging, yaml, platform, importlib
from .learning.adaptive_model import load_model, save_model, extract_features
from .policy.engine import load_mode_bridge, thresholds_for
from .analytics.energy_tracker import log_energy

def load_yaml(p):
    try:
        with open(p,'r') as f:
            return yaml.safe_load(f) or {}
    except Exception:
        return {}

def append_jsonl(path, rec):
    try:
        with open(path,'a') as f:
            f.write(json.dumps(rec)+'\n')
    except Exception:
        pass

def read_feedback(path):
    out = []
    try:
        if os.path.exists(path):
            with open(path,'r') as f:
                for line in f:
                    try: out.append(json.loads(line))
                    except Exception: continue
        if os.path.exists(path): open(path,'w').close()
    except Exception:
        pass
    return out

def detect_mode(cpu, batt_pct, plugged, cfg, prev_mode, last_active_ref):
    low = float(cfg.get('idle_cpu_threshold', 3.0))
    delay = int(cfg.get('idle_delay_secs', 120))
    now = time.time()
    if cpu is not None and cpu > low:
        last_active_ref['t'] = now
    elif (now - last_active_ref['t']) > delay:
        return 'Idle'
    if batt_pct is not None and batt_pct < 15 and not plugged:
        return 'Critical'
    return 'Interactive'

def main():
    import argparse
    ap = argparse.ArgumentParser(description='EcoScheduler v2.1 Daemon (kernel-aware)')
    ap.add_argument('--log-level', default='INFO')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO),
                        format='%(asctime)s %(levelname)s %(message)s')
    log = logging.getLogger('ecoscheduler')

    root = os.path.dirname(__file__)
    cfg = load_yaml(os.path.join(root, 'policy','config.yaml'))
    action_log = cfg.get('action_log','/tmp/es_actions.jsonl')
    feedback_log = cfg.get('feedback_log','/tmp/es_feedback.jsonl')
    model_path = cfg.get('model_path','/tmp/es_model.json')
    mode_bridge = cfg.get('mode_bridge','/tmp/es_mode.json')
    energy_log = cfg.get('energy_log','/tmp/es_energy.jsonl')
    allow_sigstop = bool(cfg.get('allow_sigstop', True))
    never_stop = [s.lower() for s in cfg.get('never_stop', [])]
    ignore_names = [s.lower() for s in cfg.get('ignore_names', [])]

    features = cfg.get('features', {})
    enable_modes = bool(features.get('dynamic_modes', True))
    enable_analytics = bool(features.get('analytics', True))
    enable_learning = bool(features.get('learning', True))

    n_feats = 7
    model = load_model(model_path, n_feats)

    last_active_ref = {'t': time.time()}
    last_mode = 'Interactive'
    hysteresis_ms = int(cfg.get('hysteresis_ms', 1500))
    last_switch_ms = 0
    base_defer = float(cfg.get('defer_threshold', 0.65))
    base_throttle = float(cfg.get('throttle_threshold', 0.45))

    if enable_modes and not os.path.exists(mode_bridge):
        try:
            with open(mode_bridge,'w') as f:
                json.dump({'profile': cfg.get('profile','Balanced')}, f)
        except Exception:
            pass

    is_windows = platform.system().lower().startswith('win')
    if is_windows:
        sched = importlib.import_module('ecoscheduler_ai.scheduler_windows')
        kb = None
    else:
        sched = importlib.import_module('ecoscheduler_ai.scheduler_linux')
        try:
            kb = importlib.import_module('ecoscheduler_ai.kernel_bridge')
            kb_ok = kb.ensure_layout()
        except Exception:
            kb = None

    while True:
        t0 = time.time()
        cpu = psutil.cpu_percent(interval=None)
        batt = getattr(psutil,'sensors_battery',lambda: None)()
        batt_pct = getattr(batt,'percent',None) if batt else None
        plugged = bool(getattr(batt,'power_plugged',False)) if batt else False

        profile = cfg.get('profile','Balanced')
        if enable_modes:
            profile = load_mode_bridge(mode_bridge, fallback=profile)
        defer_th, thrott_th = thresholds_for(profile, base_defer, base_throttle)

        mode = detect_mode(cpu, batt_pct, plugged, cfg, last_mode, last_active_ref)
        now_ms = int(time.time()*1000)
        if mode != last_mode and (now_ms - last_switch_ms) > hysteresis_ms:
            append_jsonl(action_log, {'t': time.time(), 'type':'mode', 'from': last_mode, 'to': mode, 'profile': profile,
                                      'defer_th': round(defer_th,2), 'throttle_th': round(thrott_th,2)})
            log.info(f'Mode change: {last_mode} -> {mode} (profile={profile}, defer={defer_th:.2f}, throttle={thrott_th:.2f})')
            last_mode, last_switch_ms = mode, now_ms
            if not is_windows and kb and kb.available():
                kb.set_profile(profile)

        procs = []
        for p in psutil.process_iter(attrs=['pid','name','cpu_percent']):
            try:
                nm = (p.info['name'] or '').lower()
                if any(x in nm for x in ignore_names): continue
                procs.append({'pid': p.info['pid'], 'name': nm, 'cpu': float(p.info['cpu_percent'] or 0.0)})
            except Exception:
                continue

        ctx = {'battery_pct': batt_pct, 'plugged': plugged, 'mode': mode}
        for proc in procs:
            proc['is_fg'] = proc['cpu'] > 15.0
            x, _ = extract_features(proc, ctx)
            p_defer = model.predict_proba(x)

            action = 'RUN'
            if p_defer >= defer_th and not any(s in proc['name'] for s in never_stop) and mode in ('Idle','Critical','Background'):
                action = 'DEFER'
            elif p_defer >= thrott_th:
                action = 'THROTTLE'

            if not is_windows and kb and kb.available():
                if action == "DEFER":   kb.defer_pid(proc['pid'])
                elif action == "THROTTLE": kb.throttle_pid(proc['pid'])
                else:                   kb.run_pid(proc['pid'])
            else:
                sched.apply_action(proc['pid'], action, log, allow_sigstop=allow_sigstop, dry=args.dry_run)

            append_jsonl(action_log, {'t': time.time(), 'type':'act', 'pid': proc['pid'], 'name': proc['name'], 'cpu': proc['cpu'],
                                      'mode': mode, 'profile': profile, 'p_defer': round(p_defer,3), 'action': action})

        if enable_analytics:
            log_energy(energy_log)

        if enable_learning:
            feedback = read_feedback(feedback_log)
            for fb in feedback:
                try:
                    y = 1 if fb.get('should_defer') else 0
                    x, _ = extract_features(fb['proc'], fb['ctx'])
                    model.update(x, y)
                except Exception:
                    continue
            save_model(model_path, model.w, model.b)

        elapsed = (time.time()-t0)*1000.0
        time.sleep(max(0.2, 0.8 - elapsed/1000.0))

if __name__ == '__main__':
    main()
