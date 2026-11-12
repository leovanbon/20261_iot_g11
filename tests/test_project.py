import json, os, subprocess, sys, tempfile, time, unittest
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import automatic, DEFAULTS, validate_config

class Rules(unittest.TestCase):
    def test_hysteresis_and_missing_sensor(self):
        self.assertTrue(automatic(False,26,1400,DEFAULTS))
        self.assertTrue(automatic(True,29,900,DEFAULTS))
        self.assertFalse(automatic(True,26,650,DEFAULTS))
        self.assertTrue(automatic(True,26,None,DEFAULTS))
        self.assertFalse(automatic(False,26,None,DEFAULTS))
    def test_bad_threshold(self):
        with self.assertRaises(ValueError): validate_config({**DEFAULTS,'co2_off':1100})

class EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.log=open(Path(cls.temp.name)/'run.log','w')
        cls.proc=subprocess.Popen([sys.executable,'run.py'],cwd=Path(__file__).resolve().parents[1],
                                  env={**os.environ,'DATA_DIR':cls.temp.name},stdout=cls.log,stderr=cls.log)
        for _ in range(100):
            try:
                if cls.get('/api/state')['online']: return
            except OSError: pass
            if cls.proc.poll() is not None: raise RuntimeError('Service startup failed; ports 8080/18883 must be free')
            time.sleep(.1)
        raise RuntimeError('No initial telemetry')
    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate();cls.proc.wait(timeout=10);cls.log.close();cls.temp.cleanup()
    @staticmethod
    def get(path):
        with urlopen('http://127.0.0.1:8080'+path,timeout=3) as r:return json.load(r)
    @staticmethod
    def send(kind,value):
        req=Request('http://127.0.0.1:8080/api/commands',data=json.dumps({'type':kind,'value':value}).encode(),headers={'Content-Type':'application/json'})
        with urlopen(req,timeout=5) as r:return json.load(r)
    def until(self,predicate,seconds=9):
        end=time.time()+seconds
        while time.time()<end:
            s=self.get('/api/state')
            if predicate(s):return s
            time.sleep(.2)
        self.fail('Timed out waiting for expected state')
    def test_full_flow(self):
        self.assertEqual(self.get('/api/state')['reading']['source'],'simulator')
        c=self.send('scenario','high')
        self.until(lambda s:any(x['id']==c['id'] and x['status']=='applied' for x in s['commands']))
        self.until(lambda s:s['reading']['fan'] and s['reading']['co2']>1000)
        self.send('scenario','normal');self.until(lambda s:not s['reading']['fan'])
        c=self.send('fan',True)
        self.until(lambda s:any(x['id']==c['id'] and x['status']=='rejected' for x in s['commands']))
        self.send('mode','manual');self.until(lambda s:s['reading']['mode']=='manual')
        self.send('fan',True);self.until(lambda s:s['reading']['fan'])
        self.send('scenario','sensor_error');self.until(lambda s:s['reading']['co2'] is None)
        with self.assertRaises(HTTPError) as error:self.send('config',{**DEFAULTS,'co2_off':1200})
        self.assertEqual(error.exception.code,400)
        error.exception.close()
        self.send('config',{**DEFAULTS,'temp_on':31})
        self.until(lambda s:s['reading']['config']['temp_on']==31)
        self.assertEqual(json.loads((Path(self.temp.name)/'simulator-config.json').read_text())['temp_on'],31)
        self.assertGreater(len(self.get('/api/history?hours=1')),0)
        self.send('scenario','offline');self.until(lambda s:not s['online'],seconds=18)
        self.until(lambda s:s['online'],seconds=18)
