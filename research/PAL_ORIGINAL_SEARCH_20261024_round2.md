# Additional PAL original disk search — 24 October 2026

Result: **a qualifying European PAL Starbyte Tie Break original with all
protection intact has not been acquired**. This round found one new NIB candidate
and positive catalogue evidence for three physical RAW captures. None has been
selected as the working original. The verified US DigiTek original remains
comparison-only. No known cracked game payload was downloaded or reused in this
search, and no protection patch or final game release was produced.

## New NIB: acquired, inspected, not qualified

The public SceneBase mirror supplies
[`sb169138.nib`](https://archive.org/download/cbm8-gpz-nib-x12/disks/gpz-nib.x12.SB/sb169138.nib),
336,128 bytes, SHA256
`15fa4a3b6d9654b130eb05f376c8f1186d81dd4bdb1b51ed2eb21b85dd53fec2`.
The original SceneBase renaming record restores its filename as
`gpz-nib.x12\TieBreak_a.nib`. Its catalogue history reaches the 2014 collector
set; it does not identify a physical retail disk, owner, verified publisher
master, or capture log.

Its directory reads `(C)1990 STARBYTE`. TIE-BREAK, TD, GA and GB exactly match
the previous unqualified PAL candidate, including the entire startup file.
Saved states differ, and four added user files demonstrate later writes. All
683 standard sectors validate, including track 18 sector 18. Tracks 36–41 have
no-sync flags and varied samples; neither property identifies protection by
itself. No positive original protection signature was established. These facts
do not prove a crack, but they do not authenticate intact retail protection.
Different retail issues may use different protection; the missing physical
provenance cannot be resolved by requiring a single scheme for every issue.

All 41 raw samples remain byte-for-byte intact, without sync normalization,
bad-GCR simulation or repair. Independent VICE c1541 extraction agrees on all
12 files. Diagnostic D64/G64 files are analysis products, not an original or a
finished crack. The diagnostic G64 does not reconstruct track revolutions and
is not qualified for native playback.

- Provenance: `nib-candidate-sb169138/PROVENANCE.md`.
- Disk evidence: `../analysis/disk/scenebase-sb169138/STATIC_ANALYSIS.md`.
- Original download: `../original_candidates/nib_scenebase_sb169138/`.

## Three physical flux captures: indexed, payload unavailable

Enigma's primary [Forum64 archive announcement](https://www.forum64.de/index.php?pageNo=1&thread%2F90530-hilfe-bei-aufarbeitung-von-archivierten-disketten%2F=)
publishes a [filename index](http://retronn.de/ftp/c64_archive/filelist.zip) of
physical archives, describing KryoFlux RAW captures and G64 mastering work.
The unmodified public index is retained locally (7,136,353 bytes, SHA256
`50001898ea0fa21de4409126139290b503430ae932818b7cb35a2d741228af30`).

It contains these exact target captures:

| Indexed archive or directory | RAW stream entries | Other indexed evidence |
| --- | ---: | --- |
| `c64_archive_ZrX/Rakki/TieBreak_(Starbyte_2nd_copy).7z` | 168 | Disk photo and TieBreak.txt |
| `c64_archive_ZrX/Rakki/TieBreak.7z` | 168 | Box, disk, manual, label photographs and TieBreak.txt |
| `ModifiedDrive/Rene_Meyer/Starbyte_Tie_Break` | 168 | G64 sides 0/1, disk photo, German manual and Tie_Break.txt |

The entries cover raw cylinder numbers 00–83 and both heads; this is listing
coverage, not 84 C64 tracks or a readability test. Contributor/title labels
plausibly correspond to Preservation64 sources, but no payload hashes establish
that identity. The first Rakki copy may correspond to the separately documented
nonworking source, so it must not be promoted simply because RAW exists.

Checks at both `/ftp/c64_archive/` and the published `/ftp/` content base returned
404 for the two tested exact target paths. No target bytes were obtained. The
public filelist does not promise anonymous payload access; its paths may be
internal. No credentials, directory enumeration, or access bypass was attempted.
Public Wayback matching queries did not locate a mirror. These captures remain
the strongest physical-source leads, rather than downloadable originals.

- Index inspection: `eu-search-20261024/SEARCH_REPORT.md`.
- Exact coverage: `eu-search-20261024/public-index-tiebreak-coverage.json`.
- Additional root checks: `flux-search-20261024/retronn-exact-root-path-receipts.json`.

## Expanded public collection coverage

| Search | Completed scope | Outcome |
| --- | --- | --- |
| NIB/NBZ/G64 collector metadata | 118 collection indexes and 274 source inventories | New NIB above; a separate Starbyte-layout D64; other target hits excluded as group-tagged cracks/trainers or unrelated games |
| Numbered gpz-nib.x12 images | 79 bounded header/directory attempts; 70 complete, 5 partial/nonstandard, 4 HTTP failures | New sb169138; no claim that every numbered raw image in all collections was identified |
| Arnold final-mirror ZIP | 60,420 directory entries, including 202 Originals entries and 655 raw-format filenames | No target among Originals/raw names; group-tagged ordinary Tie Break entry excluded without payload download |
| Physical/flux archives | 36 distinct items, 42,860 metadata filenames, including all 15 identified Ianoid batches | No target; two otherwise unlisted ZIP directories inspected by bounded ranges |
| Flux Capacity catalogue | 1,499 unique item records, with generic batches examined separately | No target title; wrong-platform Starbyte flux excluded |
| OneLoad64 original-input directory | Bounded v5 7-Zip header/directory listing | Sole original-input target is a TAP, not a disk; converted game payloads not extracted |
| MAME primary C64 disk catalogues | 114 original and 113 miscellaneous software entries | No target/publisher match |
| CPP original catalogue and 2015 archive listings | Public original catalogue plus G64/NBZ filenames | Only the already retained DigiTek/Starbyte US edition; no new PAL source |

The separate collector D64 is
[`swasti_fmb18_disk149b.d64`](https://archive.org/download/cbm8-swasti-fmb-part03/disks/swasti_fmb18/swasti_fmb18_disk149b.d64),
174,848 bytes, metadata SHA1 `0cc8ac7f4318e17243705af2a78b945ca2c8cded`.
Its inventory lists the expected eight files without personal additions, but no
raw companion was identified. Its game payload was not downloaded. A standard
D64 alone cannot establish raw protection track contents.

Counts describe these saved, bounded checks; they are not a claim that the
entire internet or every anonymous raw disk has been exhausted.

Detailed methods, primary links, exclusions and reproducible scripts:

- `nib-search-20261024/README.md`.
- `flux-search-20261024/FINDINGS.md`.
- `oneload-source-search-20261024/FINDINGS.md`.
- `mame-source-search-20261024/result.json`.

## Retained-input verification and remaining dependency

`python tools/audit_sources.py` passes: four downloaded G64/NBZ/NIB inputs retain
their expected SHA256 values. The new NIB's 41 saved raw samples exactly match
their input spans; its 12 extracted file hashes agree with the independent
decoder check. The audit explicitly reports
`required_protected_PAL_source_not_acquired`.

The remaining dependency is actual access to a traceable, qualifying PAL
retail capture and identification of its revision/protection. Until then the
new NIB remains an unqualified comparison, the US original is comparison-only,
and the requested final crack/loader/PAL-NTSC work cannot be completed from the
required source. No outside archivist was contacted.
