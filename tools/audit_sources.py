"""Verify retained research inputs and summarize evidence without authenticating an unqualified source."""
from pathlib import Path
import hashlib, json, struct

ROOT=Path(__file__).resolve().parents[1]
INPUTS={
 'ntsc_g64':('original_candidates/cpp_digitek_original/tie_break[digitek_1990](!).g64','ebec61d6128c313a62a13d2751f01a44d420053de0a64dd631195ae8a8b90743'),
 'ntsc_nbz':('original_candidates/cpp_digitek_original/tie_break[digitek_1990](!).nbz','c61614fb3359d1337ea996f4ef71c7c6f69ff45ba26d104e7d34969086744874'),
 'pal_candidate':('original_candidates/pal_ocean_c64games/unmodified/Adidas_Championship_Tie-Break.g64','164ae4e6d2fa0d216275dd50a44f498db2bea4e368ecbf047f7e4982bd037d26'),
 'pal_nib_candidate':('original_candidates/nib_scenebase_sb169138/sb169138.nib','15fa4a3b6d9654b130eb05f376c8f1186d81dd4bdb1b51ed2eb21b85dd53fec2'),
}

def main():
    status=json.loads((ROOT/'SOURCE_STATUS.json').read_text())
    qualification=('user_authorized_unqualified_PAL_base_selected' if status.get('working_base_adopted')
                   else 'required_protected_PAL_source_not_acquired')
    r={'qualification':qualification,
       'this_audit_does_not_authenticate_the_PAL_candidate':True,'inputs':{},'native_sessions':[]}
    for name,(relative,expected) in INPUTS.items():
        data=(ROOT/relative).read_bytes();actual=hashlib.sha256(data).hexdigest()
        assert actual==expected,(relative,actual)
        r['inputs'][name]={'path':relative,'bytes':len(data),'sha256':actual,'unchanged':True}
    for folder in ['cpp-digitek','pal-ocean']:
        d=ROOT/'analysis/disk'/folder
        decoded=json.loads((d/'decode-report.json').read_text())
        assert decoded['standard_35_track_valid_sectors']==683
        assert not decoded['standard_35_track_missing_sectors']
        assert len(decoded['files'])==8
        for item in decoded['files']:
            assert not item.get('error'),item
        independent=json.loads((d/'independent-extraction-check.json').read_text())
        assert independent['c1541_file_count']==8
        assert independent['custom_decoder_file_count']==8
        assert independent['all_eight_file_sha256_sets_equal'] is True
        r[folder]={'valid_standard_sectors':683,'extracted_files':8,
                   'decoder_report':str((d/'decode-report.json').relative_to(ROOT)),
                   'independent_check':str((d/'independent-extraction-check.json').relative_to(ROOT))}
    d=ROOT/'analysis/disk/scenebase-sb169138'
    decoded=json.loads((d/'decode-report.json').read_text())
    assert decoded['standard_35_track_valid_sectors']==683
    assert not decoded['standard_35_track_missing_sectors']
    assert not decoded['sector_conflicts'] and not decoded['file_errors']
    assert len(decoded['files'])==12
    for item in decoded['files']:
        assert hashlib.sha256(Path(item['output']).read_bytes()).hexdigest()==item['sha256']
    independent=json.loads((d/'independent-extraction-check.json').read_text())
    assert independent['returncode']==0
    assert independent['our_files']==independent['c1541_files']==12
    assert independent['sha256_multiset_equal'] is True
    comparison=json.loads((d/'pal-ocean-file-comparison.json').read_text())
    main_files={item['name']:item for item in comparison if item['name'] in ['TIE-BREAK','TD','GA','GB']}
    assert len(main_files)==4 and all(item['byte_identical'] for item in main_files.values())
    nib=(ROOT/INPUTS['pal_nib_candidate'][0]).read_bytes()
    samples=json.loads((d/'nib-sample-report.json').read_text())
    assert len(samples['tracks'])==41 and samples['native_playback_qualified'] is False
    for track in samples['tracks']:
        raw_sample=nib[track['offset']:track['offset']+track['bytes']]
        assert len(raw_sample)==8192
        assert hashlib.sha256(raw_sample).hexdigest()==track['sha256']
        assert Path(track['raw_output']).read_bytes()==raw_sample
    r['scenebase-sb169138']={'valid_standard_sectors':683,'extracted_files':12,
        'verbatim_raw_track_samples':41,'main_program_files_equal_previous_candidate':True,
        'decoder_report':str((d/'decode-report.json').relative_to(ROOT)),
        'independent_check':str((d/'independent-extraction-check.json').relative_to(ROOT)),
        'qualification':'not_qualified_for_intact_original_protection',
        'native_playback_qualified':False}
    pal=(ROOT/INPUTS['pal_candidate'][0]).read_bytes()
    count=pal[9];index=(36-1)*2;offset=struct.unpack_from('<I',pal,12+index*4)[0]
    size=struct.unpack_from('<H',pal,offset)[0];raw=pal[offset+2:offset+2+size]
    hist={f'{x:02x}':raw.count(x) for x in sorted(set(raw))}
    r['pal_track_36']={'bytes':len(raw),'histogram':hist,
                       'decision':'documented_RADWAR_signature_not_demonstrated'}
    for path in sorted((ROOT/'analysis/native').glob('*/boot.json'))+sorted((ROOT/'analysis/native').glob('*/capture.json')):
        data=json.loads(path.read_text());closure=data.get('closure',{})
        r['native_sessions'].append({'receipt':str(path.relative_to(ROOT)),
            'closure':closure,'original_unchanged':data.get('original_unchanged'),
            'successful_process_closure':closure.get('quit_acknowledged',False) and closure.get('returncode')==0 and not closure.get('kill_used',True),
            'game_or_protection_qualification_claim':False})
    out=ROOT/'analysis/source-audit.json';out.write_text(json.dumps(r,indent=2)+'\n')
    print(json.dumps({'inputs_unchanged':len(INPUTS),'valid_sectors_per_image':683,
                      'pal_track36':hist,'qualification':r['qualification']},indent=2))

if __name__=='__main__':main()
