# European original source search

Checked 24 October 2026. The required target remains an original European PAL Starbyte retail disk with protection intact. US, Ocean reissues, magazine releases, cracks and unknown snapshots are not accepted substitutes.

## GameBase originals Extras

The [GameBase v18 archive](https://archive.org/details/gbc-v18) contains `GBC_V18_01.iso`. Read-only HTTP range inspection of its ISO9660 Joliet directory found:

- `Extras/Disks/A/adidas_Championship_Tie_Break.zip`
- Archive size 80,312 bytes; ISO extent 930564, corresponding to byte offset 1,905,795,072.
- Its ZIP central directory contains only `adidas Championship Tie Break [NTSC].d64` (174,848 bytes) and `adidas Championship Tie Break [NTSC].nib` (336,128 bytes).
- `Extras/Disks/T` has no Tie Break retail original; the only similar spelling is the unrelated `Tiebreaker.zip`.

The [GameBase v19 archive](https://archive.org/details/gb64v19) has `Extras/Disks.zip`, size 896,545,908 bytes, SHA-1 from archive metadata `a01a2f230104bc8ba5eb5bb7a45f419c85dc0b0f`. Its central directory contains the same named 80,312-byte nested Adidas archive and the unrelated Tiebreaker. No separate Tie Break European original entry appears in that original-disk collection. Exact file identity between the v18 and v19 nested archives has not been checked; matching name and length are not a hash comparison.

Only directory metadata and ZIP central directories were fetched for these checks. No cracked game file was downloaded. Reproducibility scripts are `remote_gb64_iso.py`, `remote_iso_zip_metadata.py` and `remote_gb64_v19_zip_metadata.py` in this folder.

## Other results and exclusions

- [GB64 ID 7929](https://www.gb64.com/game.php?id=7929): cracker None, trainer count 0, 302 blocks, filename `a1/ADIDASTB.D64`; comments explicitly associate it with Magic Disk 64 1995/04 / Play Time 05/1995. It is a magazine reissue fallback, not authenticated Starbyte retail.
- [GB64 ID 17135](https://gb64.com/game.php?id=17135): Paramount + Alpha Flight crack with three trainers. Excluded without downloading.
- [C64games original image listing](https://www.c64games.de/phpseiten/spieledetail.php?filnummer=430) is labelled Adidas/Ocean, not a separately documented Starbyte PAL retail dump. Root agent is examining this independently.
- [8bitfiles.net](https://8bitfiles.net/) now resolves to domain parking. The [GB64 forum](https://gb64.com/forum/viewtopic.php?t=5940) records expiration of the old download service in 2022 and points to archive mirrors.
- `cbm8bit.com` and `sfodb.com` had no usable DNS service from this session. [SFODB's project description](https://www.sfodb.com/index.php?page=about) describes a physical game-box completeness/scan catalog; it is not evidence of a public protected disk-image repository.

No publicly accessible European PAL Starbyte original was authenticated by this search. This result does not imply that no preservation dump exists.

## Final public title and snapshot checks

Internet Archive's public title search returned 24 software items for the spaced,
hyphenated and joined title spellings. Metadata inspection of ambiguous results
found DOS/PC editions, a C64 D64 upload without physical-disk provenance, and an
emulated D64 entry attributed to DigiTek. These do not establish an intact
protected PAL original; no game payload from these ambiguous entries was
downloaded. Exact queries and metadata are saved as `archive-title-search.json`
and `archive-candidate-metadata.json`; the two corresponding Python scripts
repeat metadata-only searches.

The public Rulez Starbyte originals directory contained only a Leonardo tape
archive. Public Wayback CDX queries for the three observed Preservation64 PAL
Starbyte G64 URLs returned HTTP 200 with empty capture lists. The separate
availability endpoint returned HTTP 429 and was not used as evidence of absence.
Exact CDX requests/results are retained in
`original_candidates/wayback-public-cdx-results.json`.

The C64games PAL original-labelled candidate has now been audited. Track 36 is
padding, and track 18 sector 18 is ordinary valid GCR. Neither documented RADWAR
physical signature is demonstrated. No TIMEX stage was identified in its
bootstrap. This does not prove a crack, but prevents adopting it under the user's
intact-protection requirement. See `analysis/protection/PROTECTION_AUDIT.md`.
