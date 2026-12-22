"""HXtra Select. All firmware processing stays on the loopback interface."""
from pathlib import Path
import hashlib, json, os, secrets, subprocess, sys, tempfile, webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
import shutil
PROJECT=Path(__file__).resolve().parent
# Isolate the selector from upstream's web builder and its default feature set.
_workspace=tempfile.TemporaryDirectory(prefix='hxtra-source-')
ROOT=Path(_workspace.name)
for folder in ('src','tools'):
    shutil.copytree(PROJECT/folder,ROOT/folder,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
shutil.copytree(PROJECT/'select-src',ROOT,dirs_exist_ok=True)
shutil.copyfile(PROJECT/'selector.html',ROOT/'selector.html')
sys.path.insert(0,str(ROOT/'tools'))
import features, block3, build, hxf
TOKEN=secrets.token_urlsafe(24)
FLAGS={f for m in features.load() for f in features.flags(m)}-{'HX_SPLASH','HX_SPLASH_TEXT'}
FLAGS.update(['HX_NUMBERS','HX_NAM'])
COST={k:block3.cost(k) for k,_ in block3.FEATURES}
ROOM=[block3.words(n) for n in range(4)]
def validate(cfg):
    active=set(cfg['flags'])
    if active-FLAGS: raise ValueError('Unknown feature')
    slots=cfg['slots'] if 'HX_NAM' in active else 0
    if type(slots)!=int or slots not in range(1 if 'HX_NAM' in active else 0,4): raise ValueError('Invalid NAM slot count')
    if 'HX_NUMBERS' in active and 'HX_GR' not in active: raise ValueError('Select the meter first.')
    if not block3.fits(slots,active & COST.keys()): raise ValueError('Reduce NAM slots or deselect a DSP feature.')
    if 'HX_BOOT_LINE' in active:
        t=cfg['line']
        if not (t.strip() and len(t)<24 and t.isascii() and t.isprintable()): raise ValueError('Use 1 to 23 printable ASCII characters for the boot line.')
    return active,slots

def create(stock,cfg,art=b''):
    active,slots=validate(cfg)
    if hashlib.md5(stock).hexdigest() not in build.STOCK_MD5: raise ValueError('Choose the unchanged standard HX Stomp 3.80.0 file.')
    if not active: return stock
    with tempfile.TemporaryDirectory(prefix='hxselect-') as tmp:
        base=Path(tmp)
        f=base/'input.hxf'
        f.write_bytes(stock)
        dest=base/'result.hxf'
        env={k:v for k,v in os.environ.items() if not k.startswith('HX_')}
        env.update({k:'1' for k in active if k!='HX_NAM'})
        env.update(HX_NAM_SLOTS=str(slots),HX_WORK=tmp,HX_ZIG='1',PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1')
        if 'HX_BOOT_LINE' in active:env['HX_SPLASH_TEXT']=cfg['line']
        if art and 'HX_BOOT_LOGO' in active:
            import patch_splash
            path=base/'art.png'
            path.write_bytes(art)
            if patch_splash.png_size(str(path)) not in ((320,181),(320,240)): raise ValueError('Use a 320 × 181 or 320 × 240 PNG.')
            env['HX_SPLASH']=str(path)
        res=subprocess.run([sys.executable,'-u','build.py',str(f),'--no-check','-o',str(dest)],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf-8',errors='replace')
        print(res.stdout,flush=True)
        if res.returncode or 'ALL OK' not in res.stdout: raise ValueError('Build stopped. '+res.stdout[-1000:])
        data=dest.read_bytes()
        import zlib
        payload=next(raw for tag,_,_,raw in hxf._chunks(data) if tag==b'data')
        if zlib.decompress(payload)!=(base/'nam_lite.l6ia').read_bytes():raise ValueError('Output readback mismatch')
        return data

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,data,kind='text/plain; charset=utf-8',code=200):
        self.send_response(code)
        self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src blob:; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)
    def allowed(self):
        return self.path=='/'+TOKEN and self.headers.get('Host')==self.server.host
    def do_GET(self):
        if not self.allowed():return self.send_error(404)
        text=(ROOT/'selector.html').read_text(encoding='utf8')
        self.send(text.replace('%%META%%',json.dumps(dict(cost=COST,room=ROOM,flags=sorted(FLAGS)))).encode(),'text/html; charset=utf-8')
    def do_POST(self):
        if not self.allowed() or self.headers.get('Origin')!='http://'+self.server.host or not self.headers.get('X-Settings'):return self.send_error(403)
        try:
            cfg=json.loads(self.headers['X-Settings'])
            n=int(self.headers['Content-Length'])
            if not 45382014<=n<=47382014:raise ValueError('Use the original standard HX Stomp 3.80.0 file and a PNG under 2 MB.')
            data=create(self.rfile.read(45382014),cfg,self.rfile.read(n-45382014))
        except (Exception,SystemExit) as exc:return self.send(str(exc).encode(),code=400)
        self.send(data,'application/octet-stream')
if __name__=='__main__':
    with HTTPServer(('127.0.0.1',0),Handler) as server:
        server.host='127.0.0.1:'+str(server.server_port)
        url='http://'+server.host+'/'+TOKEN
        print('Keep this window open while building. Close it to stop.\n'+url,flush=True)
        if '--no-browser' not in sys.argv:webbrowser.open(url)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
