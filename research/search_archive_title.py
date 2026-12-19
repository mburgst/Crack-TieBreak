"""Public Internet Archive title search; no game downloads."""
import json, urllib.parse, urllib.request
from pathlib import Path

query='title:("Tie Break" OR Tiebreak OR "Tie-Break") AND mediatype:software'
params=urllib.parse.urlencode({'q':query,'fl[]':['identifier','title'],'rows':100,'output':'json'},doseq=True)
url='https://archive.org/advancedsearch.php?'+params
with urllib.request.urlopen(url,timeout=25) as response:
    result=json.load(response)
out={'url':url,'query':query,'response':result.get('response',{})}
Path(__file__).with_name('archive-title-search.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out['response'],indent=2))
