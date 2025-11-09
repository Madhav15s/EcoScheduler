import time, json, os
def generate_html(report_path, actions_path, energy_path, score=0):
    now = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    acts = []
    try:
        if os.path.exists(actions_path):
            with open(actions_path,"r") as f:
                acts = [json.loads(l) for l in f.readlines()[-500:] if l.strip()]
    except Exception:
        pass
    throttles = sum(1 for a in acts if a.get("type")=="act" and a.get("action")=="THROTTLE")
    defers = sum(1 for a in acts if a.get("type")=="act" and a.get("action")=="DEFER")
    runs = sum(1 for a in acts if a.get("type")=="act" and a.get("action")=="RUN")
    modes = [a for a in acts if a.get("type")=="mode"]
    html = f"""
    <html><head><meta charset='utf-8'><title>EcoScheduler Report</title>
    <style>body {{ font-family: Arial; margin: 24px; color:#222; }}
    .box {{ border:1px solid #ddd;border-radius:10px;padding:12px;margin:10px 0 }}</style></head>
    <body>
      <h2>EcoScheduler v2.1 — Sustainability Report</h2>
      <div class='box'><b>Generated:</b> {now}</div>
      <div class='box'><b>Actions (recent):</b> RUN: {runs} &nbsp; THROTTLE: {throttles} &nbsp; DEFER: {defers}</div>
      <div class='box'><b>Mode changes:</b> {len(modes)} changes recorded.</div>
      <div class='box'><b>Sustainability Score:</b> {score}/100</div>
      <p>Tip: Print this page to PDF.</p>
    </body></html>
    """
    try:
        with open(report_path,"w") as f:
            f.write(html)
        return True
    except Exception:
        return False
