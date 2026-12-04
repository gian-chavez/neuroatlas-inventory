"""Local-only inventory prototype; Python 3.10+, standard library only."""
import csv, io, json, sqlite3, os, re
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parent
DB=Path(os.environ.get('INVENTORY_DB', ROOT/'inventory.sqlite3'))
FIELDS='name institution country custodian contact species estimated_cases modalities tracers regions coverage tissue stains viability digitization plots reconstruction mri software formats metadata reference_space publications access_conditions restrictions sharing support notes'.split()
CASE_FIELDS='collection_id case_code species age sex tracer injection_site injection_volume concentration survival_time fixation section_plane section_thickness section_spacing available_series data_status notes'.split()
MODALITIES=['Anterograde tracing','Retrograde tracing','Viral tracing','Cytoarchitecture / Nissl','Myeloarchitecture','Immunohistochemistry','Receptor autoradiography','Gene expression / ISH','Golgi / morphology','MRI / DTI','Electrophysiology','Lesions / perturbations','Other']

def connect():
 c=sqlite3.connect(DB,timeout=10); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c

def init():
 with connect() as c: c.executescript((ROOT/'schema.sql').read_text())

def records(table):
 with connect() as c: rows=[dict(r) for r in c.execute(f'SELECT * FROM {table} ORDER BY id DESC')]
 if table=='collections':
  for r in rows: r['modalities']=json.loads(r['modalities'])
 return rows

def clean(data,case=False):
 if not isinstance(data,dict): raise ValueError('Expected a JSON object.')
 fields=CASE_FIELDS if case else FIELDS
 out={}
 for k in fields:
  v=data.get(k)
  if k=='modalities':
   if v is None: v=[]
   if not isinstance(v,list) or any(x not in MODALITIES for x in v): raise ValueError('Invalid modalities.')
   out[k]=json.dumps(list(dict.fromkeys(v))); continue
  if k in ('estimated_cases','collection_id'):
   if v is None or v=='': out[k]=None; continue
   if isinstance(v,bool) or not re.fullmatch(r'\d+',str(v)) or int(v)>1000000000: raise ValueError(f'Invalid {k}.')
   out[k]=int(v); continue
  if v is not None and not isinstance(v,str): raise ValueError(f'Invalid {k}.')
  v=(v or '').strip()
  if len(v)>10000: raise ValueError(f'{k} is too long.')
  out[k]=v or None
 for k in (['collection_id','case_code'] if case else ['name','institution']):
  if not out[k]: raise ValueError(f'{k.replace("_"," ")} is required.')
 return out

class Handler(BaseHTTPRequestHandler):
 def send(self,data,status=200,mime='application/json; charset=utf-8',filename=None):
  if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False).encode()
  self.send_response(status); self.send_header('Content-Type',mime); self.send_header('Content-Length',str(len(data))); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Cache-Control','no-store')
  if filename: self.send_header('Content-Disposition',f'attachment; filename="{filename}"')
  self.end_headers(); self.wfile.write(data)
 def do_GET(self):
  p=urlparse(self.path).path
  static={'/':('index.html','text/html'),'/app.js':('app.js','application/javascript'),'/style.css':('style.css','text/css')}
  if p in static:
   f,m=static[p]; return self.send((ROOT/'static'/f).read_bytes(),mime=m+'; charset=utf-8')
  if p in ('/api/collections','/api/cases'): return self.send(records(p.split('/')[-1]))
  if p=='/api/modalities': return self.send(MODALITIES)
  if p=='/api/export.json': return self.send({'schema_version':1,'collections':records('collections'),'cases':records('cases')},filename='inventory.json')
  if p in ('/api/collections.csv','/api/cases.csv'):
   table=p.split('/')[-1].split('.')[0]; fields=['id','created_at']+(FIELDS if table=='collections' else CASE_FIELDS); buf=io.StringIO(); w=csv.DictWriter(buf,fieldnames=fields); w.writeheader()
   for r in records(table):
    for k,v in r.items():
     if isinstance(v,list): v='; '.join(v)
     if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')): v="'"+v
     r[k]=v
    w.writerow(r)
   return self.send(buf.getvalue().encode('utf-8-sig'),mime='text/csv; charset=utf-8',filename=table+'.csv')
  self.send({'error':'Not found'},404)
 def do_POST(self): self.write_record()
 def do_PUT(self): self.write_record()
 def write_record(self):
  match=re.fullmatch(r'/api/(collections|cases)(?:/(\d+))?',urlparse(self.path).path)
  if not match or (self.command=='POST')!=(match.group(2) is None): return self.send({'error':'Not found'},404)
  # Reject cross-origin writes, including simple requests from unrelated web pages.
  origin=self.headers.get('Origin'); host=self.headers.get('Host')
  if origin and origin!=f'http://{host}': return self.send({'error':'Origin rejected'},403)
  if self.headers.get_content_type()!='application/json': return self.send({'error':'JSON required'},415)
  try:
   n=int(self.headers.get('Content-Length','0'))
   if not 0<n<=200000: raise ValueError('Invalid request size.')
   table=match.group(1); row=clean(json.loads(self.rfile.read(n)),table=='cases'); rid=match.group(2)
   with connect() as c:
    if rid:
     cur=c.execute(f'UPDATE {table} SET '+','.join(k+'=?' for k in row)+' WHERE id=?',(*row.values(),int(rid)))
     if not cur.rowcount: return self.send({'error':'Record not found'},404)
    else:
     cur=c.execute(f'INSERT INTO {table} ('+','.join(row)+') VALUES ('+','.join('?' for _ in row)+')',tuple(row.values())); rid=cur.lastrowid
   self.send({'id':int(rid)},200 if match.group(2) else 201)
  except (ValueError,TypeError,UnicodeError) as e: self.send({'error':str(e)},400)
  except sqlite3.IntegrityError: self.send({'error':'Invalid collection reference or duplicate case code.'},409)

if __name__=='__main__':
 init(); port=int(os.environ.get('PORT','8000')); print(f'Inventory running at http://127.0.0.1:{port} (Ctrl+C to stop)',flush=True); ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
