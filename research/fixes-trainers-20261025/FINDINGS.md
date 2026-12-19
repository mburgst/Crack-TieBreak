# Tie Break trainer and fix references — 25 October 2026

The historical **+3** trainer has concrete choices for preventing point losses, winning every set, and a 1–6 selector labelled as sets. The labels are now verified from a public scene reference; their implementations were not copied. No primary source inspected here names a specific repaired save/tournament bug.

## Research-only reference and provenance

The public [Alpha Flight / Crash Cracker Group / Paramount release #31291](https://csdb.dk/release/?id=31291) credits Sting for the crack, trainer and docs. Its comments identify it as an import of [#175357](https://csdb.dk/release/?id=175357). The page publishes [this ZIP](http://csdb.dk/getinternalfile.php/20201/TieBreak+3-Paramount&AlphaFlight.ZIP), which was acquired unchanged with HTTP 200 on 25 October 2026:

- ZIP: **48,053 bytes**, SHA256 `fc042423cd031f19f1e5cf5e692e12f767535e3d97a7030847501f5443dc6721`.
- Only member: `TIEBREAK.D64`, 174,848 bytes, SHA256 `6d47c23e30db4d1e7d6b61a6592bb950e1d55e6de93208857c75e09e903c4440`.
- Isolated location: `scene-reference-31291/`. It is explicitly a **scene reference, never a game base or release payload**.

The acquired archive's ordinary public link had not been denied. Release pages #175357, #250384, #203248, #175488 and the separate intro/screenshot links returned web-tool restricted-URL failures. Those resources were not retried with alternate views or clients. A later domain-restricted search also reported a robots limitation. Exact returned evidence is in [web-receipts.json](web-receipts.json); the ZIP's native headers and transfer receipt are saved separately.

Our sector-chain extraction script extracted reference PRGs without modifying the D64. The installed UNP64 v2.41 removed four packing layers from the first PRG. Only screen-code menu text was transcribed and shared with the independent original-core analysis agent. This work did not transplant a trainer handler, patch byte sequence or other scene code into the game project.

## Actual trainer labels

| Historical option label | Follow-up choice | What is established |
| --- | --- | --- |
| **Never lose a point** | Player 1 or 2 | An optional point-loss prevention trainer for a chosen side is advertised by the menu. |
| **Win every set** | Player 1 or 2 | A chosen-side set-winning option is advertised. The precise scoring trigger still needs independent tracing/testing. |
| **Play 6 sets** | 1–6 | The old wording is ambiguous: it must not be assumed to mean best-of-six or six actual match sets. Determine the original counter's meaning before naming a new option. |

[historical-trainer-labels.json](historical-trainer-labels.json) records the exact questions, selectors, addresses within the unpacked reference, source hashes and each unpacking pass. This is stronger than inferring three functions from the title's `+3`, but it is **static label evidence**, not behavioral certification.

Two bounded native reference boots, without code/register patches, stayed in the first CCG scrolling intro despite keyboard-buffer and joyport-1 FIRE inputs. Their screenshots are retained as diagnostics and are not presented as trainer screenshots. Both owned VICE processes closed, and the reference PRG remained unchanged. No additional attempt was required to establish the statically recovered text.

No energy, stamina, opponent-weakness, maximum-power or speed option was found among these historical trainer labels. That does not imply that such a new trainer could not be implemented independently.

## Bug-fix evidence and limits

| Primary reference | Concrete evidence | Missing evidence |
| --- | --- | --- |
| [#175488, Tiebreak V2 / Genesis Project](https://csdb.dk/release/?id=175488) | The preserved 25 October catalogue copy credits Snacky for Bug-Fix and lists no download, referring to Another Sending. | No bug list or changed behavior. Fresh page fetch was unavailable. |
| [#175487, Another Sending](https://csdb.dk/release/?id=175487) | The previously acquired primary announcement was re-read locally. It states that Starbyte's game had bugs and that Snacky was commissioned to make a corrected V2. | No individual defect, reproduction steps, save-format detail or patch description. |
| [#250384, Napalm / Paramount import](https://csdb.dk/release/?id=250384) | Existing research records an NTSC-fix credit for Extremist. | Fresh fetch was unavailable; no address or specific timing behavior is described in the retained notes. Treat NTSC behavior as a test target, not a copied fix. |
| [#203248, Action](https://csdb.dk/release/?id=203248) | Existing metadata says 100% / 200%. | Percentage labels do not identify a gameplay repair. Fresh fetch was unavailable. |
| [#31291](https://csdb.dk/release/?id=31291) | Accessible fresh metadata/comments and the reference's own intro claim a working version. | No specific repaired defect. An import is not independent evidence of a repair. |

The primary V2 catalogue and announcement receipts already retained under `research/mirror-search-20261025/protected-edition/` were inspected offline rather than re-fetching denied pages. The announcement D64 remains under `research/references/` with previously recorded SHA256 `d449b6ba461c2e777a5817d00b300c0304f369db39bc90116631e778f6184ca7`.

Twenty targeted trainer/bug searches returned no additional specific C64 save/tournament defect in primary evidence. Modern Big Ant TIEBREAK bugs, other-platform software, unrelated tennis rules and broad manual snippets were excluded. A developer interview's Rings of Medusa bug anecdote is about a different game and does not establish a Tie Break defect. The absence of a precise bug description here is a research limit, not proof that the original is bug-free.

Existing original inputs and root status/code were untouched. New trainer/fix patches must be derived from the user-authorized PAL original and validated on relevant game paths. This branch supplies historical option functions and evidence only.
