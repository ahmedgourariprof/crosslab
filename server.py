#!/usr/bin/env python3
"""CrossLab local Wi-Fi: standard Python only, one writer and multiple readers."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import argparse, json, secrets, time, threading, hmac, socket, mimetypes, os
from urllib.parse import urlparse
ROOT = Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--port',type=int,default=8080)
parser.add_argument('--bind',default='0.0.0.0')
parser.add_argument('--data',default='crosslab-data/state.json')
args=parser.parse_args()
DATA=Path(args.data).resolve()
DATA.parent.mkdir(parents=True,exist_ok=True)
PIN=secrets.token_urlsafe(7)
LOCK=threading.RLock()
SESSIONS={}
ATTEMPTS={}
WRITER=None
REV=0
STATE=None
try:
    saved=json.loads(DATA.read_text(encoding='utf-8'));REV=saved['revision'];STATE=saved['state']
except FileNotFoundError: pass
except Exception as e: raise SystemExit(f'Impossible de lire la sauvegarde : {e}. Ne pas écraser le fichier.')
FILES={'/':'index.html','/index.html':'index.html','/app.js':'app.js','/qr.js':'qr.js','/style.css':'style.css','/icon.svg':'icon.svg','/manifest.webmanifest':'manifest.webmanifest','/sw.js':'sw.js','/sync.js':'sync.js'}
def save(new_state,revision):
    temp=DATA.with_suffix('.tmp')
    temp.write_text(json.dumps({'revision':revision,'state':new_state},ensure_ascii=False),encoding='utf-8')
    os.replace(temp,DATA)
def valid_state(s):
    if not isinstance(s,dict) or not isinstance(s.get('event'),dict): return False
    if not all(isinstance(s.get(k),list) for k in ('students','races','roles','logs','incidents','awards','captures')):return False
    bibs=[p.get('bib') for p in s['students'] if isinstance(p,dict)]
    return len(bibs)==len(s['students'])==len(set(bibs)) and all(isinstance(b,int) and b>0 for b in bibs)
class Handler(BaseHTTPRequestHandler):
    def log_message(self,fmt,*args): pass
    def answer(self,obj,code=200):
        b=json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(code);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
    def body(self):
        n=int(self.headers.get('Content-Length','0'))
        if n<1 or n>20*1024*1024: raise ValueError('Taille de données invalide')
        return json.loads(self.rfile.read(n))
    def session(self):
        tok=self.headers.get('X-CrossLab-Session','')
        s=SESSIONS.get(tok)
        if not s or time.time()-s['last']>4*3600:return None,None
        s['last']=time.time()
        return tok,s
    def do_GET(self):
        path=urlparse(self.path).path
        if path=='/api/local/info':return self.answer({'local':True,'version':1})
        if path=='/api/local/state':
            with LOCK:
                tok,s=self.session()
                if not s:return self.answer({'error':'Session expirée. Reconnectez-vous.'},401)
                return self.answer({'state':STATE,'revision':REV,'mode':s['mode'],'serverTime':int(time.time()*1000)})
        f=FILES.get(path)
        if not f:return self.answer({'error':'Introuvable'},404)
        data=(ROOT/f).read_bytes();self.send_response(200);self.send_header('Content-Type',mimetypes.guess_type(f)[0] or 'application/octet-stream');self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
    def do_POST(self):
        global WRITER,STATE,REV
        path=urlparse(self.path).path
        if self.headers.get('Origin') not in (None,'http://'+self.headers.get('Host',''),'https://'+self.headers.get('Host','')):return self.answer({'error':'Origine refusée'},403)
        try:d=self.body()
        except Exception:return self.answer({'error':'Données invalides'},400)
        with LOCK:
            if path=='/api/local/login':
                ip=self.client_address[0];att=ATTEMPTS.get(ip,(0,time.time()))
                if time.time()-att[1]>300:att=(0,time.time())
                if att[0]>=10:return self.answer({'error':'Trop de tentatives. Attendez 5 minutes.'},429)
                if not hmac.compare_digest(str(d.get('pin','')),PIN):
                    ATTEMPTS[ip]=(att[0]+1,att[1]);return self.answer({'error':'Code incorrect.'},403)
                ATTEMPTS.pop(ip,None)
                mode=d.get('mode')
                if mode not in ('writer','viewer'):return self.answer({'error':'Mode invalide.'},400)
                if mode=='writer' and WRITER and WRITER in SESSIONS and time.time()-SESSIONS[WRITER]['last']<120 and not d.get('takeover'):
                    return self.answer({'error':'Une tablette contrôle déjà la saisie. Déconnectez-la avant de prendre la main.'},409)
                if mode=='writer' and WRITER: SESSIONS.pop(WRITER,None)
                token=secrets.token_urlsafe(24);SESSIONS[token]={'mode':mode,'last':time.time()}
                if mode=='writer':WRITER=token
                return self.answer({'token':token,'mode':mode,'state':STATE,'revision':REV,'serverTime':int(time.time()*1000)})
            tok,s=self.session()
            if not s:return self.answer({'error':'Session expirée. Reconnectez-vous.'},401)
            if path=='/api/local/logout':
                if WRITER==tok: WRITER=None
                SESSIONS.pop(tok,None);return self.answer({'ok':True})
            if path=='/api/local/state':
                if s['mode']!='writer' or WRITER!=tok:return self.answer({'error':'Lecture seule.'},403)
                if d.get('revision')!=REV:return self.answer({'error':'Version divergente : ne pas écraser les résultats. Exportez votre sauvegarde locale.'},409)
                new=d.get('state')
                if not valid_state(new):return self.answer({'error':'Données invalides ou dossards en double.'},400)
                try:save(new,REV+1)
                except OSError:return self.answer({'error':'Impossible de sauvegarder sur l’ordinateur.'},500)
                STATE=new;REV+=1
                return self.answer({'ok':True,'revision':REV})
            return self.answer({'error':'Introuvable'},404)
def local_ip():
    try:
        # The UDP socket is not transmitting data; route selection discovers the LAN address.
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.connect(('192.0.2.1',9));return s.getsockname()[0]
    except OSError:return 'ADRESSE_IP_DU_PC'
print('\nCrossLab – serveur local',flush=True)
print(f'Ordinateur : http://localhost:{args.port}',flush=True)
print(f'Tablettes : http://{local_ip()}:{args.port}',flush=True)
print(f'Code d’accès temporaire : {PIN}',flush=True)
print('Gardez le terminal ouvert. Réseau Wi-Fi local de confiance uniquement.',flush=True)
ThreadingHTTPServer((args.bind,args.port),Handler).serve_forever()
