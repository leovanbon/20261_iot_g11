import json
import os
import subprocess

HOST = os.getenv('MQTT_HOST', '127.0.0.1')
PORT = os.getenv('MQTT_PORT', '18883')
BASE = 'g11/room01'
DEFAULTS = {'temp_on': 30, 'temp_off': 28, 'co2_on': 1000, 'co2_off': 800}

def publish(topic, payload):
    subprocess.run(['mosquitto_pub', '-h', HOST, '-p', PORT, '-q', '1', '-t', BASE+'/'+topic,
                    '-m', json.dumps(payload)], check=True, timeout=5, stdout=subprocess.DEVNULL)

def subscribe(topic):
    return subprocess.Popen(['mosquitto_sub', '-h', HOST, '-p', PORT, '-q', '1', '-v', '-t', BASE+'/'+topic],
                            stdout=subprocess.PIPE, text=True)

def validate_config(c):
    if set(c) != set(DEFAULTS):
        raise ValueError('Cần đủ bốn ngưỡng')
    if any(type(v) not in (float, int) for v in c.values()):
        raise ValueError('Ngưỡng phải là số')
    if not (-40 <= c['temp_off'] < c['temp_on'] <= 80 and 0 <= c['co2_off'] < c['co2_on'] <= 5000):
        raise ValueError('Ngưỡng tắt phải nhỏ hơn ngưỡng bật; nhiệt độ -40..80, CO₂ 0..5000')
    return c

def automatic(fan, temperature, co2, config):
    if temperature is None or co2 is None:
        return fan
    if temperature > config['temp_on'] or co2 > config['co2_on']:
        return True
    if temperature < config['temp_off'] and co2 < config['co2_off']:
        return False
    return fan
