import os
import json, sys, time, threading, math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import DEFAULTS, automatic, validate_config, publish, subscribe
ROOT=Path(__file__).resolve().parents[1]
FILE=Path(os.getenv('DATA_DIR',str(ROOT/'data')))/'simulator-config.json'
FILE.parent.mkdir(exist_ok=True)
try: config=validate_config(json.loads(FILE.read_text()))
except (OSError,ValueError): config=DEFAULTS.copy()
lock=threading.RLock()
state={'config':config,'mode':'auto','fan':False,'scenario':'normal'}
offline_until=0

def commands():
    global offline_until
    while True:
        proc=subscribe('command')
        try:
            for line in proc.stdout:
                try:
                    p=json.loads(line.split(' ',1)[1])
                    with lock:
                        if time.time()<offline_until: continue
                        if p['expires_at']<time.time(): raise ValueError('Lệnh hết hạn')
                        k,v=p['type'],p['value']
                        if k=='mode' and v in ('auto','manual'): state['mode']=v
                        elif k=='fan' and type(v) is bool:
                            if state['mode']!='manual': raise ValueError('Chuyển sang thủ công trước')
                            state['fan']=v
                        elif k=='config':
                            validate_config(v)
                            tmp=FILE.with_suffix('.tmp'); tmp.write_text(json.dumps(v)); tmp.replace(FILE)
                            state['config']=v
                        elif k=='scenario' and v in ('normal','high','sensor_error','offline'):
                            if v=='offline': offline_until=time.time()+25
                            else: state['scenario']=v
                        else: raise ValueError('Lệnh không hợp lệ')
                    publish('ack',{'id':p['id'],'status':'applied'})
                except (ValueError,KeyError,TypeError) as e:
                    if isinstance(locals().get('p'),dict) and 'id' in p:
                        publish('ack',{'id':p['id'],'status':'rejected','error':str(e)})
        finally:
            proc.terminate(); proc.wait()
        time.sleep(2)

threading.Thread(target=commands,daemon=True).start()
while True:
    with lock:
        high=state['scenario']=='high'; error=state['scenario']=='sensor_error'
        t=round((32 if high else 26)+math.sin(time.time()/15)*0.3,1)
        co2=None if error else round((1400 if high else 650)+math.sin(time.time()/10)*20)
        if state['mode']=='auto': state['fan']=automatic(state['fan'],t,co2,state['config'])
        payload={'device_id':'esp32-sim-01','source':'simulator','temperature':t,'humidity':60,
                 'co2':co2,'sensor_error':error,'alarm':t>state['config']['temp_on'] or (co2 is not None and co2>state['config']['co2_on']),
                 'measured_at':time.time(),**state}
        online=time.time()>=offline_until
    print(json.dumps(payload),flush=True)
    if online:
        try: publish('telemetry',payload)
        except Exception as e: print('MQTT offline:',str(e),flush=True)
    time.sleep(5)
