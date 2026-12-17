"""Run local MQTT broker, backend and optional simulator; Ctrl-C stops all."""
import argparse
import ipaddress
import subprocess, sys, time, signal, shutil, socket, os
from tempfile import TemporaryDirectory
from pathlib import Path
from backend.access import load_site
ROOT=Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--no-simulator', action='store_true')
parser.add_argument('--web-port', type=int, default=8080)
parser.add_argument('--mqtt-port', type=int, default=18883)
parser.add_argument('--site-config', type=Path, help='JSON with rooms, user accounts and permissions')
parser.add_argument('--broker-config', type=Path, help='Use a Mosquitto control file with credentials and room ACLs')
parser.add_argument('--esp32-lan', type=ipaddress.IPv4Address, metavar='LAPTOP_IP',
                    help='Listen on this local IPv4 address for the physical ESP32')
args = parser.parse_args()
if not all(1 <= port <= 65535 for port in (args.web_port, args.mqtt_port)) or args.web_port == args.mqtt_port:
    parser.error('HTTP and MQTT ports must be different and between 1 and 65535')
if args.esp32_lan and (not args.esp32_lan.is_private or args.esp32_lan.is_unspecified
                      or args.esp32_lan.is_loopback or args.esp32_lan.is_link_local):
    parser.error('--esp32-lan requires the laptop LAN IPv4 address')
for executable in ('mosquitto','mosquitto_pub','mosquitto_sub'):
    if not shutil.which(executable): sys.exit('Missing '+executable)
for port in (args.mqtt_port, args.web_port):
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try: s.bind(('127.0.0.1',port))
        except OSError: sys.exit(f'Port {port} is already used')
children=[]
temp_dir = None
def stop(*args): raise KeyboardInterrupt
signal.signal(signal.SIGTERM,stop)
try:
    mqtt_env = {**os.environ, 'MQTT_HOST': '127.0.0.1', 'MQTT_PORT': str(args.mqtt_port),
                'IOT_SOURCE': 'hardware' if args.esp32_lan else 'simulator',
                'IOT_WEB_PORT': str(args.web_port)}
    if args.site_config:
        mqtt_env['IOT_SITE_CONFIG'] = str(args.site_config.resolve())
    rooms, _ = load_site(mqtt_env)
    broker_config = args.broker_config.resolve() if args.broker_config else ROOT / 'mosquitto.conf'
    if not args.broker_config and (args.esp32_lan or args.mqtt_port != 18883):
        temp_dir = TemporaryDirectory()
        config = broker_config.read_text().replace('listener 18883 ', f'listener {args.mqtt_port} ')
        if args.esp32_lan:
            acl_path = Path(temp_dir.name) / 'hardware.acl'
            acl_path.write_text(''.join(
                f'topic read g11/{room.id}/command\n'
                f'topic write g11/{room.id}/telemetry\n'
                f'topic write g11/{room.id}/ack\n'
                for room in rooms.values() if room.source == 'hardware'
            ))
            config = 'per_listener_settings true\n' + config
            config += f'\nlistener {args.mqtt_port} {args.esp32_lan}\nallow_anonymous true\nacl_file {acl_path}\n'
            print(f'ESP32 MQTT broker: {args.esp32_lan}:{args.mqtt_port}', flush=True)
        broker_config = Path(temp_dir.name) / 'mosquitto.conf'
        broker_config.write_text(config)
    children.append(subprocess.Popen(['mosquitto','-c',str(broker_config)],cwd=ROOT,start_new_session=True))
    time.sleep(.5)
    children.append(subprocess.Popen([sys.executable,'backend/server.py'],cwd=ROOT,start_new_session=True,
                                     env=mqtt_env))
    if not args.no_simulator:
        for room in rooms.values():
            if room.source == 'simulator':
                children.append(subprocess.Popen(
                    [sys.executable, 'simulator/device.py'], cwd=ROOT, start_new_session=True,
                    env={**mqtt_env, 'IOT_ROOM_ID': room.id, 'IOT_DEVICE_ID': room.device_id},
                ))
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
    if temp_dir:
        temp_dir.cleanup()
