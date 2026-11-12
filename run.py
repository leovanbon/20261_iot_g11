"""Run local MQTT broker, backend and optional simulator; Ctrl-C stops all."""
import subprocess, sys, time, signal, shutil, socket, os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
for executable in ('mosquitto','mosquitto_pub','mosquitto_sub'):
    if not shutil.which(executable): sys.exit('Missing '+executable)
for port in (18883,8080):
    with socket.socket() as s:
        try: s.bind(('127.0.0.1',port))
        except OSError: sys.exit(f'Port {port} is already used')
children=[]
def stop(*args): raise KeyboardInterrupt
signal.signal(signal.SIGTERM,stop)
try:
    children.append(subprocess.Popen(['mosquitto','-c',str(ROOT/'mosquitto.conf')],cwd=ROOT,start_new_session=True))
    time.sleep(.5)
    children.append(subprocess.Popen([sys.executable,'backend/server.py'],cwd=ROOT,start_new_session=True))
    if '--no-simulator' not in sys.argv:
        children.append(subprocess.Popen([sys.executable,'simulator/device.py'],cwd=ROOT,start_new_session=True))
    while True:
        if any(p.poll() is not None for p in children): raise RuntimeError('A service stopped')
        time.sleep(1)
except KeyboardInterrupt: pass
finally:
    # Stop service process groups, including their MQTT subscriber children.
    for p in reversed(children):
        os.killpg(p.pid, signal.SIGTERM) if p.poll() is None else None
    for p in children:
        try: p.wait(timeout=5)
        except subprocess.TimeoutExpired: p.kill(); p.wait()
