> Later update, 2026-10-24: A public European PAL Ocean/Starbyte original candidate was subsequently acquired from C64games entry 430. It is the Ocean edition of the Starbyte game. See pal_ocean_c64games/PROVENANCE_REVIEW.md for exact source declaration, hashes and limits. The findings below about the unavailable German Starbyte-publisher disk remain unchanged; statements about the Ocean candidate not being acquired describe the earlier search stage.
# Original-image source research (2026-10-24)

Requested target remains the original PAL Starbyte retail release. It has not been acquired from a public source yet. No cracked release was downloaded for this research.

## Acquired original US distribution for a separate comparison

The public Internet Archive C64 Preservation Project 10th Anniversary Collection provides a verified original image named `tie_break[digitek_1990](!)`. Both the G64 and original NBZ were acquired individually from the two parent ZIP files, avoiding a bulk download.

- Item: https://archive.org/details/C64_Preservation_Project_10th_Anniversary_Collection
- Metadata: https://archive.org/metadata/C64_Preservation_Project_10th_Anniversary_Collection
- G64 listing: https://archive.org/download/C64_Preservation_Project_10th_Anniversary_Collection/C64_Preservation_Project_10th_Anniversary_Collection_G64.zip.txt
- NBZ listing: https://archive.org/download/C64_Preservation_Project_10th_Anniversary_Collection/C64_Preservation_Project_10th_Anniversary_Collection.zip.txt
- Live CPP disk database: https://rittwage.github.io/disks.json

The live database record 2535 says publisher DigiTek / Starbyte, 1990, contributors mattl, jerry, dc, verified, protection none. The archive metadata identifies the C64 Preservation Project as creator, 2015-11-07 collection date, 2015-11-27 public date, and softwarelibrary@textfiles.com as uploader. The item description presents this as the publicly released anniversary preservation collection. This is an original US distribution, not the requested German/PAL Starbyte retail image. Hashes and exact download URLs are in cpp_digitek_provenance.json.

The G64 and NBZ listings contain no other Tie Break edition. Tiebreaker by Kingsoft is a different game and excluded.

## PAL Starbyte physical sources located, binary access restricted

https://preservation64.de/index.php?title=Tie_Break documents six physical retail disks. Source 1: Starbyte, German/PAL, Rene Meyer collection, archived 2017-09-08 by enigma, verified working. Source 2: Starbyte EU/PAL, archived 2013-12-01 by Rakki, verified by enigma. Source 3 is nonworking/possibly modified and excluded. Sources 4 and 5 are US DigiTek/Starbyte NTSC. Source 6 is UK/PAL, archived 2026-07-18, verified working.

Original G64 links for the preferred independent PAL sources:

- https://preservation64.de/images/8/82/Starbyte_Tie_Break_s0.g64
- https://preservation64.de/images/0/0d/TieBreak_s0.g64
- https://preservation64.de/images/f/f4/Starbyte_TieBreak_CZ_s0.g64

All binary URLs return HTTP 401 Basic Authentication Required. Public metadata can be read. The user has no Preservation64 login; no restricted-access workaround attempted. The original G64 files have not been downloaded. The empty original_candidates folder initially created is not evidence of an acquired image.

Preservation64 labels all six Starbyte/DigiTek disk sources as protection None and side1 empty. That does not justify saying every historical edition lacks runtime protection. See the primary interview below.

## Protection evidence

Primary first-hand source: Snacky interview by Jazzcat in Recollection #1 (2006): https://www.atlantis-prophecy.org/recollection/?id_interview=161&load=interviews . Snacky says Tie Break was his first TIMEX crack and took nearly a week. He describes raster/IRQ based memory decryption and guesses the early version was v2. This is evidence that a protected Tie Break edition existed, but does not identify the exact retail variant by disk hash. Disk-protection metadata and runtime TIMEX checks must be distinguished and verified on acquired bytes.

Ocean Adidas Championship Tie Break is a different distribution of the same game. https://preservation64.de/index.php?title=Adidas_Championship_Tie_Break documents UK/PAL retail original, dumped from physical disk 2019-10-03 by stefan_h, verified by enigma, protection RADWAR. https://preservation64.de/index.php?title=RADWAR describes track36 signature and bad GCR on track18 sector18. Its public binary G64 and flux downloads also return 401. It was not acquired and is not selected as the base.

## Rejected/unqualified sources

- C64games.de Starbyte Tie-Break entry4045 provides patched D64, no original-disk image. Excluded.
- C64games.de Adidas entry430 offers original G64 but is Ocean distribution. No download after Starbyte-only steering.
- Hitmen hardware list calls Tie Break original because of original Starbyte adapter support, but actual link is TieBreak+3-Paramount&AlphaFlight.zip. It is a crack; excluded without downloading.
- Gamebase64 entry17135 explicitly names Paramount & Alpha Flight and three trainers. Not an original source.
- Internet Archive individual D64 item d64_Tie_Break_1990_Starbyte_Software has no physical-original provenance. Not acquired.
- Myrient public archive service closed2026-03-31; no files accessible.

Originalness cannot be inferred from .g64 extension alone; preservation provenance and the actual loader/protection bytes remain the qualification gate.


## Final public-source checks (2026-10-24)

The readable Starbyte directory at https://c64.rulez.org/pub/c64/Originals/Starbyte/ contains only Leonardo-tape-.rar, no Tie Break. Public Wayback CDX queries of the three observed PAL Starbyte G64 URLs (Source 1, Source 2 and Source 6), filtered for HTTP 200 captures, each returned HTTP 200 and an empty JSON result array. Exact queries/results are saved in wayback-public-cdx-results.json. The alternative archive.org availability API returned HTTP 429 and was not used to infer absence. No usable public archived PAL Starbyte original was found.
