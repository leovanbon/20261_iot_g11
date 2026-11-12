import os
import json, math, sqlite3, threading, time, uuid, sys
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import publish, subscribe, validate_config
ROOT = Path(__file__).resolve().parents[1]
DB = Path(os.getenv('DATA_DIR', str(ROOT/'data')))/'room.sqlite'
DB.parent.mkdir(exist_ok=True)

def connection():
    db = sqlite3.connect(DB, timeout=10)
    db.row_factory = sqlite3.Row
    return db

with connection() as db:
    db.executescript('''PRAGMA journal_mode=WAL;
    CREATE TABLE IF NOT EXISTS readings(id INTEGER PRIMARY KEY, received REAL, payload TEXT);
    CREATE INDEX IF NOT EXISTS readings_time ON readings(received);
    CREATE TABLE IF NOT EXISTS commands(id TEXT PRIMARY KEY, created REAL, payload TEXT, status TEXT, response TEXT);
    ''')

def ingest(topic, p):
    with connection() as db:
        if topic.endswith('/telemetry'):
            if p.get('device_id') != 'esp32-sim-01' or p.get('source') != 'simulator':
                raise ValueError('Unknown simulator')
            for k, bounds in [('temperature',(-40,80)),('humidity',(0,100)),('co2',(0,5000))]:
                v = p.get(k)
                if v is not None and (type(v) not in (int,float) or not math.isfinite(v) or not bounds[0] <= v <= bounds[1]):
                    raise ValueError('Invalid measurement')
            if type(p.get('fan')) is not bool or p.get('mode') not in ('auto','manual'):
                raise ValueError('Invalid state')
            validate_config(p['config'])
            db.execute('INSERT INTO readings(received,payload) VALUES(?,?)',(time.time(),json.dumps(p)))
            db.execute('DELETE FROM readings WHERE received < ?', (time.time()-7*86400,))
        elif topic.endswith('/ack'):
            if p.get('status') not in ('applied','rejected'): return
            db.execute('UPDATE commands SET status=?,response=? WHERE id=? AND status IN (\'pending\',\'timeout\',\'send_failed\')',
                       (p['status'],json.dumps(p),p.get('id')))

def listener():
    while True:
        proc = subscribe('+')
        try:
            for line in proc.stdout:
                try:
                    topic, payload = line.strip().split(' ',1)
                    ingest(topic,json.loads(payload))
                except (ValueError, KeyError, TypeError) as e:
                    print('Ignored MQTT:',e,flush=True)
        finally:
            proc.terminate()
            proc.wait()
        time.sleep(2)

class Handler(BaseHTTPRequestHandler):
    def reply(self, data, status=200):
        body=json.dumps(data,ensure_ascii=False,allow_nan=False).encode()
        self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Cache-Control','no-store'); self.send_header('Content-Length',str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        url=urlparse(self.path)
        if url.path == '/api/state':
            with connection() as db:
                row=db.execute('SELECT * FROM readings ORDER BY id DESC LIMIT 1').fetchone()
                db.execute("UPDATE commands SET status='timeout' WHERE status='pending' AND created < ?",(time.time()-15,))
                cmds=[dict(r) for r in db.execute('SELECT * FROM commands ORDER BY created DESC LIMIT 10')]
            self.reply({'online': bool(row and time.time()-row['received']<15),
                        'last_received':row['received'] if row else None,
                        'reading':json.loads(row['payload']) if row else None,'commands':cmds})
        elif url.path == '/api/history':
            try: hours=float(parse_qs(url.query).get('hours',['1'])[0])
            except ValueError: return self.reply({'error':'hours không hợp lệ'},400)
            if not math.isfinite(hours) or not 0 < hours <=168: return self.reply({'error':'hours: 0..168'},400)
            with connection() as db:
                rows=db.execute('SELECT received,payload FROM readings WHERE received>=? ORDER BY received',(time.time()-hours*3600,)).fetchall()
            step=max(1,math.ceil(len(rows)/600))
            sampled=rows[::step]
            if rows and (not sampled or sampled[-1]['received'] != rows[-1]['received']): sampled.append(rows[-1])
            self.reply([{'received':r['received'],**json.loads(r['payload'])} for r in sampled])
        elif url.path in ('/','/app.js','/style.css'):
            name={'/':'index.html','/app.js':'app.js','/style.css':'style.css'}[url.path]
            data=(ROOT/'web'/name).read_bytes()
            self.send_response(200); self.send_header('Content-Type',{'index.html':'text/html; charset=utf-8','app.js':'text/javascript; charset=utf-8','style.css':'text/css'}[name])
            self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data)
        else: self.reply({'error':'Not found'},404)

    def do_POST(self):
        if self.path != '/api/commands': return self.reply({'error':'Not found'},404)
        try:
            if self.headers.get('Content-Type','').split(';')[0] != 'application/json': raise ValueError('JSON required')
            size=int(self.headers.get('Content-Length','0'))
            if not 0 < size <=4096: raise ValueError('Invalid body length')
            p=json.loads(self.rfile.read(size))
            if not isinstance(p,dict): raise ValueError('Object required')
            kind=p.get('type'); value=p.get('value')
            if kind=='mode' and value not in ('auto','manual'): raise ValueError('Invalid mode')
            elif kind=='fan' and type(value) is not bool: raise ValueError('Invalid fan')
            elif kind=='config': validate_config(value)
            elif kind=='scenario' and value not in ('normal','high','sensor_error','offline'): raise ValueError('Invalid scenario')
            elif kind not in ('mode','fan','config','scenario'): raise ValueError('Invalid command')
            ident=uuid.uuid4().hex
            cmd={'id':ident,'type':kind,'value':value,'expires_at':time.time()+15}
            with connection() as db:
                db.execute('INSERT INTO commands VALUES(?,?,?,?,NULL)',(ident,time.time(),json.dumps(cmd),'pending'))
            try: publish('command',cmd)
            except Exception:
                with connection() as db: db.execute("UPDATE commands SET status='send_failed' WHERE id=?",(ident,))
                return self.reply({'id':ident,'error':'Không kết nối được broker'},503)
            self.reply({'id':ident,'status':'pending'},202)
        except (ValueError,TypeError,KeyError) as e: self.reply({'error':str(e)},400)

if __name__=='__main__':
    threading.Thread(target=listener,daemon=True).start()
    print('Dashboard http://127.0.0.1:8080',flush=True)
    ThreadingHTTPServer(('127.0.0.1',8080),Handler).serve_forever()
