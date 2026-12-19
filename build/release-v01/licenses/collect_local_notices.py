"""Copy actual local vendor notices; never modify pristine upstream artifacts."""
from pathlib import Path
import hashlib, html, json, re

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).parent
CC65 = ROOT/'tools/vendor/cc65-snapshot-20261024'
KRILL = ROOT/'tools/vendor/krill-v194'
DALI = KRILL/'upstream/loader/tools/dali'
rows = []
read_hashes = {}

def sha(data):return hashlib.sha256(data).hexdigest()
def source_read(path):
    data = path.read_bytes()
    read_hashes[path] = sha(data)
    return data
def notice(path, target, data=None, method='byte-identical copy', source_url=None, lines=None):
    original = source_read(path)
    value = original if data is None else data
    destination = OUT/target
    destination.parent.mkdir(parents=True,exist_ok=True)
    destination.write_bytes(value)
    rows.append({'file':target,'bytes':len(value),'sha256':sha(value),
        'source':str(path.relative_to(ROOT)),'source_bytes':len(original),'source_sha256':sha(original),
        'method':method,'source_url':source_url,'source_lines':lines})

for name, section in [('ca65','18'),('ld65','8')]:
    source = CC65/'upstream/html'/f'{name}.html'
    raw = source_read(source).decode('utf-8')
    marker = f'<H2><A NAME="s{section}">'
    start = raw.index(marker)
    fragment = raw[start:raw.index('</BODY>',start)]
    startline = raw[:start].count('\n')+1
    text = re.sub(r'<[^>]+>','',fragment)
    text = html.unescape(text).strip()+'\n'
    notice(source,f'cc65/{name}-COPYRIGHT.html',fragment.encode(),
        'Byte-exact UTF-8 HTML section, including original numbered-list structure',
        f'https://cc65.github.io/doc/{name}.html#s{section}',[startline,startline+fragment.count('\n')])
    notice(source,f'cc65/{name}-COPYRIGHT.txt',text.encode(),
        'Complete copyright/license section extracted as plain text without changing its terms',
        f'https://cc65.github.io/doc/{name}.html#s{section}',[startline,startline+fragment.count('\n')])
notice(CC65/'PROVENANCE.md','cc65/PROVENANCE.md')
notice(KRILL/'upstream/loader/README','Krill-v194-README.txt',source_url='https://csdb.dk/getinternalfile.php/238373/loader-v194.zip')

# This version's C wrapper has no license/copyright header. Keep exact evidence
# instead of inventing one; the official Bitfire project license is separate.
dali_raw = source_read(DALI/'dali.c')
prefix = b'\n'.join(dali_raw.split(b'\n')[:14])+b'\n'
notice(DALI/'dali.c','Dali-v0.3-C-source-header.txt',prefix,
    'Exact first 14 source lines; diagnostic provenance, not a claimed license header',lines=[1,14])
sfx = source_read(DALI/'sfx.asm')
end = sfx.index(b'!cpu')
notice(DALI/'sfx.asm','Dali-v0.3-SFX-LICENSE.txt',sfx[:end],
    'Exact initial semicolon-comment copyright/license block',lines=[1,sfx[:end].count(b'\n')])
for filename in ['LICENSE','LICENSE.zlib.md','LICENSE.cc0.md']:
    notice(DALI/'salvador'/filename,'salvador/'+filename)
notice(DALI/'salvador/src/libdivsufsort/LICENSE','libdivsufsort/LICENSE')
div = source_read(DALI/'salvador/src/libdivsufsort/lib/divsufsort.c')
end = div.index(b'*/')+2
notice(DALI/'salvador/src/libdivsufsort/lib/divsufsort.c','libdivsufsort/COPYRIGHT-header.txt',div[:end]+b'\n',
    'Exact initial comment with 2003-2008 copyright and full MIT terms',lines=[1,div[:end].count(b'\n')+1])
match = source_read(DALI/'salvador/src/matchfinder.c')
end = match.index(b'*/')+2
notice(DALI/'salvador/src/matchfinder.c','salvador/matchfinder-COPYRIGHT-header.txt',match[:end]+b'\n',
    'Exact initial comment identifying Emmanuel Marty / Eric Biggers CC0 dedication',lines=[1,match[:end].count(b'\n')+1])

tools=[]
for path, role, url in [
    (CC65/'upstream/bin/ca65.exe','Unmodified Windows assembler','https://sourceforge.net/projects/cc65/files/cc65-snapshot-win32.zip/download'),
    (CC65/'upstream/bin/ld65.exe','Unmodified Windows linker','https://sourceforge.net/projects/cc65/files/cc65-snapshot-win32.zip/download'),
    (ROOT/'build/loader/dali-krill-v194.exe','Locally rebuilt matching Dali v0.3 / Salvador; Windows temp-file shim','https://csdb.dk/getinternalfile.php/238373/loader-v194.zip'),
    (KRILL/'loader-v194.zip','Unmodified original Krill source/tool archive; embedded third-party notices retained','https://csdb.dk/getinternalfile.php/238373/loader-v194.zip'),
]:
    data=source_read(path)
    tools.append({'path':str(path.relative_to(ROOT)),'bytes':len(data),'sha256':sha(data),'role':role,'acquisition_url':url})
for path in [DALI/'dali.c', ROOT/'build/loader/dali-work/dali.c']:
    data=source_read(path)
    tools.append({'path':str(path.relative_to(ROOT)),'bytes':len(data),'sha256':sha(data),'role':'Dali wrapper source identity'})
assert read_hashes[DALI/'dali.c']==read_hashes[ROOT/'build/loader/dali-work/dali.c']
shim=ROOT/'build/loader/dali-work/windows-tempfile.h'
notice(shim,'Dali-Windows-portability-shim.h',method='Byte-identical local shim; explicitly marked local, not upstream')

for filename in ['Bitfire-LICENSE.txt','official-bitfire-web-receipts.json']:
    data=(OUT/filename).read_bytes()
    rows.append({'file':filename,'bytes':len(data),'sha256':sha(data),
        'source_url':'https://github.com/bboxy/bitfire/blob/master/LICENSE',
        'method':'Verbatim text extraction from official rendered license page' if filename.endswith('.txt') else 'Preserved web-tool receipt'})
assert all(sha(path.read_bytes())==digest for path,digest in read_hashes.items())
manifest={'date':'2026-10-25','scope':'Redistribution notices for ca65/ld65 and the exact Krill-bundled Dali/Salvador tool build',
    'pristine_vendor_files_modified':False,'external_cc65_fetch_needed':False,'tools':tools,'notices':rows,
    'findings':{
        'ca65_ld65':'Their bundled HTML copyright sections explicitly permit binary/source redistribution under the retained zlib-style terms.',
        'krill':'Retain full README, attribution Loader by Krill, and mark local modifications; third-party tools retain their own licenses.',
        'dali_wrapper':'Bundled dali.c has no license header; official Bitfire project LICENSE supplies the author BSD-3-Clause notice. The official project README explicitly places its Dali wrapper under packer/dali.',
        'dali_embedded_sfx':'The actual bundled SFX assembly has a Tobias Bindhammer 2021 BSD-style notice, copied verbatim.',
        'salvador':'Zlib terms except matchfinder.c CC0, with full included license texts retained.',
        'libdivsufsort':'MIT notice retained, plus compiled-source copyright header covering 2003-2008.',
        'local_dali_build':'No codec source edits: use matching Dali v0.3. A locally marked, force-included Windows temporary-file shim supplies host portability.',
        'limitations':'The Bitfire notice is copied from its official current license page; the raw-link request was unavailable and not retried. It is not represented as a license header present in Krill\'s bundled dali.c.'}}
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({'notices':len(rows),'tools_and_source_identities':len(tools),'all_read_vendor_inputs_unchanged':True},indent=2))
