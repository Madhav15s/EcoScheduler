# EcoScheduler v2.1 — Kernel-Aware Sustainable AI

- Linux: cgroups v2 (cpu.weight, cpu.max, io.*, cgroup.freeze)
- Windows: SetPriorityClass (hooks ready for Job Objects CPU caps)
- Online learning AI + live feedback
- Streamlit dashboard + one-click launchers

## Linux/WSL
```
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
chmod +x run_ecoscheduler.sh
./run_ecoscheduler.sh
```

Enable cgroups v2 on WSL if needed:
/etc/wsl.conf:
[boot]
systemd=true
Then `wsl --shutdown`

## Windows
```
python -m venv .venv
.\.venv\Scriptsctivate
pip install -r requirements.txt
run_ecoscheduler.bat
```
