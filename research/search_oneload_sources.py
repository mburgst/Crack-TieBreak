"""Public archive metadata discovery for original input images; no converted game downloads."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json, urllib.request, urllib.parse

OUT=Path(__file__).resolve().parent/'oneload-source-search-20261024'
OUT.mkdir(exist_ok=True)
QUERIES=['title:(OneLoad64 OR "One Load 64")',
         'identifier:(*oneload* OR *one-load*)',
         '"OneLoad64-Games-Collection-v5.7z"']

def query(q):
    u='https://archive.org/advancedsearch.php?'+urllib.parse.urlencode({'q':q,'fl[]':['identifier','title'],'rows':100,'output':'json'},doseq=True)
    try:
        with urllib.request.urlopen(u,timeout=30) as r:result=json.load(r)
        return {'query':q,'url':u,'response':result.get('response',{})}
    except Exception as e:return {'query':q,'url':u,'error':repr(e)}

with ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(query,QUERIES))
(OUT/'queries.json').write_text(json.dumps(results,indent=2)+'\n')
ids=sorted({d['identifier'] for r in results for d in r.get('response',{}).get('docs',[])})

def item(ident):
    u='https://archive.org/metadata/'+ident
    try:
        with urllib.request.urlopen(u,timeout=30) as r:raw=json.load(r)
        (OUT/(ident+'.json')).write_text(json.dumps(raw,indent=2)+'\n')
        return {'id':ident,'title':raw.get('metadata',{}).get('title'),
            'files':[{k:f.get(k) for k in ['name','size','sha1','private']} for f in raw.get('files',[])
                     if f.get('name','').lower().endswith(('.7z','.zip','.txt','.xml','.torrent'))]}
    except Exception as e:return {'id':ident,'error':repr(e)}

with ThreadPoolExecutor(max_workers=4) as pool:items=list(pool.map(item,ids))
(OUT/'summary.json').write_text(json.dumps(items,indent=2)+'\n')
print(json.dumps(items,indent=2))
