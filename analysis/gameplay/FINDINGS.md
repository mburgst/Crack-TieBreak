# Independently derived trainer verification, 2026-10-25

The selected unmodified PAL core is `$0b00-$cfef`, 50,416 bytes, SHA256 `29e1f443b51dcd7e4f599645138060923e9f80113b979dfdb9c9bd834fbab6f4`. Base authorization and provenance limits are recorded in `research/BASE_SELECTION_20261025.md`; it is not an authenticated intact RADWAR capture. This analysis uses its native handoff RAM and resident scoring routines. No historical crack patch bytes or trainer implementation were read or reused.

`src/release/trainer_hooks.inc` is a ca65 current-PC include. At `$0900` it occupies 104 bytes through `$0967`, including one private scratch byte. It uses no additional zero page. Menu option bytes are `$0af1` for points, `$0af2` for completed sets, `$0af3` for match length. Points/sets accept 0 off, 1 player/team 1, 2 player/team 2; match length accepts 0 default or first to 1..3 completed sets.

## Patches and meaning

| Address | Expected original | Replacement | Effect |
| --- | --- | --- | --- |
| `$b1b4` | `ad 8f b1` (`LDA $b18f`) | `JSR hook_point` | When enabled, sets the point winner to `$b97d XOR (chosen-1)`, then performs the displaced load. The original normal/tiebreak scoring and court-side remapping remain active. |
| `$b2b1` | `ee 06 b3` (`INC $b306`) | `JSR hook_set` | Runs only after the original routine completes a set. If the chosen side lost that set, exchanges its two game totals before the original completed-set recount and match decision. Restores A/X/Y and the displaced INC's flags. |
| `$ace0` | `20 95 b1` (`JSR $b195`) | `JSR hook_match` | Calls the original initializer, then optionally replaces `$4b` with 1..3 sets required to win. Preserves the initializer's register/flag contract. |

The regular point-array index is physical winner XOR `$b191` (server/court orientation at the start of that game). Tiebreak indexing is physical winner XOR `$b97d` (player 1's current side). `$b25b` converts the ordinary game winner through both fields to obtain the logical player/team index. Forcing a raw point-array index would select the wrong player after some side changes; the hook changes the physical winner before the original conversion.

The game has ten result bytes at `$b2fc-$b305`: two game totals for each of five sets. `$b306` is the one-based current set number, `$b307` the tiebreak flag; `$b2f8/$b2f9` are completed sets won. Thus `$4b` means sets **required to win**, not total sets played. First-to-4..6 can need seven to eleven sets and would overwrite adjacent state. The historical ambiguous "play 6 sets" label is not a safe implementation specification. This version deliberately limits its own option to 1..3.

The completed-set trainer changes the finished set's visible game totals when necessary, so the resulting winner and displayed set score agree. It does not alter ordinary rallies or points until that boundary. In doubles the result arrays represent the two teams.

## Tests

`python analysis/gameplay/verify_trainers.py` assembles the actual include using the vendored ca65/ld65 and executes it with the original scoring routines in py65. `trainer-tests.json` records 1,796 passing cases: 288 points-off comparisons, 576 points-on cases, 280 games-off comparisons, 560 completed-set cases, 30 set-hook register/flag checks, 32 match-length cases and 30 device-load instruction checks. Cases include both court orientations, both starting-server orientations, deuce/advantage, tiebreaks, all five legal set slots and rejected match-length values. Off behavior is compared against original resident memory/register results; point-on behavior is compared against the original routine supplied with the intended physical winner.

`native-routines-01/result.json` records 15 passing native PAL VICE scoring fixtures: five point cases, four set cases including slots 1/3/5, and six match-length options including rejected 4/6. These alter only private test RAM and preserve the original snapshot. Its later menu-input attempt used the old ineffective helper; its black screenshots do **not** qualify menu navigation or gameplay. The corrected `verify_trainers_native.py` now contains only the meaningful routine fixtures.

Native gameplay qualification is recorded separately, with failed attempts retained. No complete-match or physical-hardware certification is inferred from routine fixtures.

`native-auto-doubles-01/result.json` is a successful natural gameplay check. Real original menu input selected doubles with four COMPUTER players (`$41-$45 = 04 00 00 00 00`); menu flags chose team 2 for points/sets and first to one set. The original game reached `$b1b4` through a natural AI rally. At that boundary physical winner=0, player 1's physical side=1 and the starting-server side=1; the point hook and original scorer advanced counters `00 00 -> 00 01`, the expected team-2 slot. The first-to-one initializer was also verified. `natural-point.png` shows the actual game court and players, and `after-point.vsf`/RAM preserve that state. This natural point happened to be won by the selected team already; the forced reversal cases are separately exercised by the original-code oracle and native synthetic fixtures.

`native-auto-doubles-progress-01/result.json` continued that naturally scored state for two seconds at PAL Speed=100, without game code/register/score edits. It measured 99 raster-zero IRQs and 100 second-phase sprite IRQs, animation advanced `$b1 -> $14`, the ball's active state changed and all four player objects moved. `court-progress.png` is the second on-court image. Both processes closed through acknowledged VICE quit, with no forced kill. This establishes a natural doubles point and continued rendering/task progress; it does not claim a complete match.

`native-auto-singles-01` positively selected two COMPUTER players (`02 00 00`) and reached match initialization with first-to-one, but no point checkpoint arrived inside its 45-second bound. That smoke is incomplete and is not counted as passed. The earlier all-FIRE scripts selected humans. No new game bug or fix is inferred from either bounded input/qualification limit.

## Save-device fix

All six resident SETLFS sites use `LDX #8` (`a2 08`) at `$8570`, `$85bb`, `$85d5`, `$8c8b`, `$8cdc`, `$8cf6`. Replacing these with `LDX $ba` (`a6 ba`) routes ranking/tournament load, scratch and save operations through the selected KERNAL device. Each site's following call is `JSR $ffba`. `patches.json` records all exact expectations. The 30 py65 instruction cases cover device numbers 8, 9, 10, 11 and 30; native full I/O round trips are a separate release test. This is an observed hardcoded-device limitation, not an invented historical bug claim.

## Native input test correction

The pre-existing test helper named `joystick` sends VICE binary command `$a2`, which is joyport I/O simulation rather than modern joystick injection. Bundled VICE 3.10 rejects newer command `$a3` with `$83` (unsupported). The working legacy menu path is resource `JoyPort1Device=37`, zero-based `$a2` port 0, active-low values `$ff` neutral, `$fd` down, `$ef` fire. The installed device masks even `$ff` to `$1f`, falsely holding the original RUN/STOP/pause input low during gameplay. The actual workaround is to return `JoyPort1Device` to 1 (normal neutral joystick) at match initialization, before playing. Current upstream's I/O-simulation reader ORs `$e0` into the result; bundled 3.10 lacks that behavior. No game code patch is warranted for this test-fixture error.

`native-joystick-03/result.json` proves actual menu selection 0 -> 1 -> 2 and entry into singles/player/racket/court menus, with rendered images. Its default control selections are **HUMAN**, not computer: `$42-$45=$ff` denotes humans, while nonnegative values are computer character indices. The rendered `step-04.png` explicitly shows HUMAN selected and COMPUTER below it. The original code at `$aeee` skips automatic serve generation for negative controller entries. Earlier scripts' descriptions claiming that all-FIRE defaults selected computers are incorrect; those natural-scoring attempts therefore do not establish a game fault. `auto_singles.py` selects COMPUTER explicitly using DOWN before FIRE for each player.

`native-gameplay-irq-01/result.json` measured 30 raster-zero IRQs, 31 second-phase sprite IRQs and 31 original display-field waits over about 0.6 seconds. `native-gameplay-progress-01` shows the two human player objects moving to their serve positions and both readiness events arriving; it then waits for human play as expected. These checks establish rendering, frame progression and task movement, not a full match. Primary VICE source was inspected and saved locally as `vice-monitor-binary-primary.c`, `vice-monitor-primary.c`, `vice-joyport-primary.h` and `vice-io-simulation-primary.c`; current upstream and bundled 3.10 differ in high-bit masking. Primary URLs: https://github.com/VICE-Team/svn-mirror/blob/main/vice/src/monitor/monitor_binary.c and https://github.com/VICE-Team/svn-mirror/blob/main/vice/src/joyport/joyport_io_sim.c .

## PAL/NTSC limits

The PAL and depacked US game core are identical; that is not a timing fix. The existing `analysis/timing/AUDIT.md` identifies the physical-field menu/music tick, gameplay frame counter and animation phase. Root integration owns the logical-frame gates and independently scaled NTSC SID frequency tables. These trainer hooks do not alter timing, sprite IRQ scheduling or audio.
