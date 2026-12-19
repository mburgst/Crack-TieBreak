"""Inspect public metadata only for ambiguously named archive search results."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json, urllib.request

ids=['adidas-championship-tie-break_202205','tie-break_1990','tiebreak',
     'd64_adidas_Championship_Tie_Break_1990_Starbyte_Software']

def inspect(ident):
    url='https://archive.org/metadata/'+ident
    try:
        with urllib.request.urlopen(url,timeout=25) as response:data=json.load(response)
        return {'identifier':ident,'url':url,'metadata':data.get('metadata',{}),
                'files':[{k:f.get(k) for k in ['name','size','sha1','format']} for f in data.get('files',[])]}
    except Exception as e:return {'identifier':ident,'url':url,'error':repr(e)}

with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(inspect,ids))
Path(__file__).with_name('archive-candidate-metadata.json').write_text(json.dumps(results,indent=2)+'\n')
for r in results:
    meta=r.get('metadata',{})
    print(json.dumps({'identifier':r['identifier'],'description':meta.get('description'),
        'subject':meta.get('subject'),'platform':meta.get('emulator'),
        'files':[f['name'] for f in r.get('files',[])],'error':r.get('error')},indent=2))
