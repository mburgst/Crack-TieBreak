# PAL/NTSC timing audit - inspection candidate only

No game patches or release artifacts were created. The inspected core comes
from the c64games PAL Ocean G64 candidate, whose intact-protection provenance
is on hold: it lacks the expected track-36 signature. Its resident game bytes
match the original CPP US retail core over $0b00-$cfef, but that comparison
cannot qualify this PAL source as an untouched protected original.

Input for static analysis:
`analysis/disk/pal-ocean/pal-core-memory.bin`, core range $0b00-$cfef,
SHA256 `29e1f443b51dcd7e4f599645138060923e9f80113b979dfdb9c9bd834fbab6f4`.

## Existing behavior

No PAL/NTSC detection or rate conversion was found in the resident frame and
music paths. The US retail core has exactly the same bytes. Successful NTSC
boot therefore does not establish equal real-time behavior to PAL.

### Menu IRQ

- $9706 initializes menu music through $2a00, installs IRQ $974b, and sets
  raster compare zero with $d011 bit 7 cleared.
- $974b acknowledges raster IRQ, banks in KERNAL, scans keyboard ($ff9f),
  reads GETIN ($ffe4), saves key at $977b, restores RAM banking, then calls
  music update $2a03, RNG $c4d1, and increments frame counter $9b0e.
- These happen once per physical video field. On NTSC the original therefore
  updates menu music about 19.35% more often per second than on normal PAL.
- $96e4 is display setup, not a timing loop.

### Gameplay raster scheduling

- $9975 clears SID, installs raster IRQ $99bc, initializes $9b0e, and enables
  raster compare zero.
- $99bc publishes VIC screen/scroll state and the first sprite set. It schedules
  IRQ $9a74 at raster `max(50,230-2*($9fac-8))`. It then increments animation
  phase $9b0d at $9a5f and frame counter $9b0e at $9a62.
- $9a74 publishes additional multiplexed sprite state and always restores
  raster-zero IRQ $99bc. These raster positions fall inside both PAL and NTSC
  frames; they must remain active on every physical field.
- $9f64 loads $9b0e and polls until it changes, clears it, and JMPs $0403.
  $0403 is a sound-effect tick, copied from the original $4003 source by the
  game entry $805a-$806f. It is not the main game loop entry.
- Display swap $9f93/$9f84 tailcalls $9f64. Rendering paths $a0d1/$a146/$a194/
  $a224 and court/display event loop $a692 also call it. It is the central
  field-paced wait boundary.
- The game uses a cooperative task scheduler: $22fd starts it; $2344 yields
  saved register/stack context and selects the next runnable task via $229f.
  Ball/player tasks can therefore advance on scheduler turns, with the display
  task's field wait pacing the round. Native step-count evidence is still
  required to establish exactly one physics tick per accepted logical frame.
- $bbcf uses $9b0d >> 3 for player animation. Gating only $9b0e would leave
  animation running at NTSC speed.

## Music and pitch

The menu player has JMP API $2a00/$2a03/$2a06. Player update enters $2d40.
Its timer divider is $2a6f/$2a93; frequency writes occur at $35e8/$35f5.
The absolute note-frequency table is 95 little-endian words at $2ad9-$2b96,
referenced by $30db/$30e1/$30f2/$30f8/$3277/$3280/$32ce/$32d7/$3848/$384e.

TD contains a relocated copy of this player: API $8000/$8003/$8006,
note table $80d9-$8196. Original title IRQ $0a18 calls $8003 once per physical
field. A rate fixer must cover title and menu independently.

Skipping excess update calls corrects tempo but does not correct SID pitch.
SID frequency registers use the machine clock. Absolute note tables, pitch
slides/vibrato deltas, and gameplay SFX frequency trajectories need a separate
clock-ratio audit. The SFX player writes frequency at copied $04ad/$04b8 and
$04c7/$04d2 (original source $40ad/$40b8/$40c7/$40d2). A table-only music patch
would leave SFX and some relative modulation paths uncorrected.

## Proposed minimal design after source qualification

1. Detect actual video geometry at startup before any game IRQ. Measure the
   end of the $d011 high-raster region and, if supporting all C64 variants,
   cycles per line with an otherwise unused CIA timer. A binary raster-count
   detector distinguishes usual PAL/NTSC but does not distinguish PAL-N's
   65-cycle lines from normal PAL's 63-cycle lines. Preserve CIA/banking state.
2. Keep all raster setup and both sprite IRQ phases on every physical field.
3. At raster zero compute one logical-tick decision using a fractional phase
   accumulator. For normal PAL accept every field. On normal NTSC accept at
   the original PAL rate. Gate $9b0d and $9b0e together, preserving their order.
   Retain the first-stage IRQ's register and flag restoration on skipped ticks.
4. Gate title/music updates to the same logical rate; keep keyboard scans and
   raster acknowledgement every physical field. Gate menu RNG if matching
   the PAL sequence of logical ticks is intended.
5. Keep SFX advancement tied to accepted waits at $9f64. Verify that every
   physics task executes at the expected rate under the cooperative scheduler.
6. Audit pitch separately, including relative slides and SFX; do not claim
   PAL-equivalent sound based on update-rate gating alone.
7. Measure worst-case native CPU budget, multiplexing, singles/doubles, all
   court types and modes, scrolling, ball trajectories, SFX/music, long waits,
   disk save/load transitions, and held-frame presentation. No hardware or
   complete PAL/NTSC qualification has been performed by this static audit.

The 5-of-6 shortcut is approximately right for modern NTSC, but it runs
49.85522 logical ticks/second versus PAL's 50.12454: roughly 0.54% slow. Use
an accumulator when matching the PAL clock is the actual requirement.

### Rate arithmetic from primary VICE timing definitions

The [official VICE c64.h](https://github.com/VICE-Team/svn-mirror/blob/main/vice/src/c64/c64.h)
defines PAL 985248 Hz / (312*63) cycles and NTSC 1022730 Hz / (263*65) cycles.
The figures below are derived from these definitions, not native game tests.

| Model | Physical fields/sec | PAL target ratio | Q16 accepted-tick increment |
|---|---:|---:|---:|
| Normal PAL | 50.124542 | 1 | Always accept |
| Normal NTSC | 59.826265 | 0.837835057 | $d67c (54908) |
| Old NTSC | 60.992963 | 0.821808613 | $d262 (53858) |
| PAL-N | 50.465483 | 0.993244073 | $fe45 (65093) |

Normal NTSC's Q16 approximation yields 50.124215 logical ticks/sec. Frequency
registers preserving PAL pitch would scale by 985248/1022730 = 0.963351031
on NTSC; PAL-N requires its own ratio. These values are design inputs awaiting
source-qualified implementation and native verification.
