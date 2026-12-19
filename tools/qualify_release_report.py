"""Consolidate hash-bound native and structural evidence for this exact disk."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/release-v01'
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
disk=OUT/'TieBreak-OurVersion-v01.d64';digest=sha(disk)
paths=['analysis/native/our-v01-qualified-ntsc8/result.json',
       'analysis/native/our-v01-qualified-pal9save/result.json',
       'analysis/native/our-v01-qualified-ntscold8/result.json',
       'analysis/native/our-v01-qualified-fallback8/result.json',
       'analysis/native/our-v01-qualified-dma8-02/result.json']
cases=[]
for p in paths:
    d=read(p);assert d['passed'] and d['core_exact'] and d['disk_sha256']==digest and d['release_disk_unchanged'],p
    c=d['closure'];assert c['quit_acknowledged'] and c['returncode']==0 and not c['kill_used'],p
    cases.append({'receipt':p,'receipt_sha256':sha(ROOT/p),'machine':d['machine'],'device':d['device'],
                  'fallback':d['fallback'],'dma_boot':bool(d.get('dma_boot')),'options':d['options'],
                  'physical_menu_fields':d['menu_physical_fields'],'logical_menu_ticks':d['menu_logical_ticks'],
                  'save_roundtrips':d.get('save_roundtrips',[]),'passed':True})
loader=read('build/loader/manifest.json');assert loader['qualification']['native_vice_matrix_passed'] and loader['qualification']['proof_hashes_match']
trainer=read('analysis/gameplay/trainer-tests.json');assert trainer['passed'] and trainer['total_cases']==1796
entry=(ROOT/'analysis/native/our-v01-qualified-pal9save/entry-ram.bin').read_bytes()
assert hashlib.sha256(entry[0x900:0x968]).hexdigest()==trainer['hooks']['sha256']
natural=read('analysis/gameplay/native-auto-doubles-01/result.json');assert natural['passed'] and natural['trainer_point']['after']=='0001'
progress=read('analysis/gameplay/native-auto-doubles-progress-01/result.json');assert progress['passed']
audit=read('build/release-v01/disk-audit.json');assert audit['status']=='pass'
out={'version':'v01','passed':True,'disk_sha256':digest,'disk_bytes':disk.stat().st_size,
     'scope':'Local release checks in native VICE 3.10 plus original-routine and DOS audits; not physical hardware certification',
     'native_release_cases':cases,'loader_matrix':loader['qualification'],'trainer_routine_cases':1796,
     'trainer_hooks_sha256':trainer['hooks']['sha256'],'native_trainer_routine_cases':15,
     'natural_doubles_point':{'receipt':'analysis/gameplay/native-auto-doubles-01/result.json','passed':True,
          'scope':natural['scope'],'selected_team':2,'point_before':'0000','point_after':'0001',
          'binding':'Continued earlier own-release menu snapshot with identical trainer-hook bytes; not an entire final-disk playthrough'},
     'doubles_progress':{'receipt':'analysis/gameplay/native-auto-doubles-progress-01/result.json','passed':True,
                         'first_raster_phase_hits':progress['hits']['0x99bc']['hits'],
                         'second_raster_phase_hits':progress['hits']['0x9a74']['hits'],
                         'scope':progress['scope']},
     'disk_audit':{'path':'build/release-v01/disk-audit.json','sha256':sha(ROOT/'build/release-v01/disk-audit.json')},
     'physical_hardware_tested':False,'complete_match_or_tournament_tested':False,
     'source_permission':'research/BASE_SELECTION_20261025.md','RADWAR_removal_from_verified_protected_original_demonstrated':False,
     'limits':['No full match/tournament qualification or device-specific hardware certification.',
               'NTSC relative SID modulation and gameplay SFX pitch are not claimed identical to PAL; PAL-N is not separately corrected.',
               'Unspecified historical V2 fixes were not invented or claimed.']}
(OUT/'qualification.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'passed':True,'disk_sha256':digest,'release_boot_cases':len(cases),'loader_cases':8,
                  'trainer_cases':1796,'natural_doubles_point':True},indent=2))
