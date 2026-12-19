# PAL candidate protection and cold-start audit

Input G64 SHA256: 164ae4e6d2fa0d216275dd50a44f498db2bea4e368ecbf047f7e4982bd037d26.

## Source qualification result

The C64games image is explicitly labelled Originaldisk by that site, but has not qualified as an intact protected original for this project. Its track 36 contains 6,249 bytes $55 and one byte $ff. Tracks 37 through 42 are identical. These tracks contain no decoded sync records. The independent physical Ocean original documented at https://preservation64.de/index.php?title=Adidas_Championship_Tie_Break specifies RADWAR, and https://preservation64.de/index.php?title=RADWAR specifies a signature on track 36 plus bad GCR at track 18, sector 18.

The acquired candidate's track 18/sector 18 header is checksum-valid; its associated data record is checksum-valid and has standard GCR trailer $0000. Thus neither documented physical signature has been demonstrated in this candidate. A different retail master, incomplete/normalized image, or modification remains possible. The evidence does not identify which explanation is correct, so it does not justify accusing the image of being a crack. It also does not justify claiming successful removal of RADWAR.

The historical primary interview with Snacky establishes that a TIMEX-protected Tie Break existed. It does not identify this image. Here, GA and GB are already plaintext, and their full combined payload exactly matches the native original-candidate handoff at $801e. No TIMEX decryption stage was identified in the inspected bootstrap or its IRQ. That finite observation must not be generalized to every edition of the game.

## Actual startup and loader

The BASIC stub starts at $080e. At $0906 it copies $0b49-$0f48 to $0500-$08ff. The installer at $0500 sets the KERNAL LOAD vector $0330/$0331 to $0519. That loader uses a 1541 drive program uploaded from C64 $06f7-$08f6 to drive $0400-$05ff. Its M-E command starts at drive $046c. The drive code installs a standard sector transfer routine, checks standard sector data checksum and follows file links. No request for track 36 or a RADWAR signature comparison was found in this program. This is an identified fastloader, not by itself evidence of copy protection.

The C64 fastloader hardcodes device 8 at $06aa and $06b3 despite the outer bootstrap using $ba for SETLFS. This is a concrete replacement target for alternate device numbers and multiple-drive compatibility.

TD is loaded at $5000 for title bitmap/music. The title raster IRQ at $0a18 scans the keyboard through KERNAL, calls music at $8003 and acknowledges the VIC interrupt. After a keypress the bootstrap disables the title IRQ, stops the music, loads GA at $0b00 and GB at $7000, then jumps to $801e. There is no need to preserve the title loader or its low-memory residue to reconstruct the observed plaintext game entry.

## Core handoff and cold state

GA and GB form 50,416 contiguous bytes at $0b00-$cfef, SHA256 29e1f443b51dcd7e4f599645138060923e9f80113b979dfdb9c9bd834fbab6f4. The native candidate boot with true 1541 emulation, drive traps disabled and keyboard input only reached $801e with these exact bytes; see analysis/native/pal-handoff-01/capture.json. This proves the candidate's native handoff content, not the authenticity of missing physical signatures.

At $801e the core independently:

- Disables IRQ, clears the entire stack page and sets SP=$ff.
- Sets $01=$36 and blanks the display.
- Calls CLALL, IOINIT and RESTOR, restoring normal KERNAL vectors.
- Masks and acknowledges both CIA interrupt sources.
- Sets $9d=0.
- Copies its own music player from $4000-$42ff to $0400-$06ff.
- Installs RAM NMI vector $80b3, an RTI.
- Sets $01=$35 and installs its menu raster IRQ at $974b through $9706.
- Initializes the music and menu frame counter, then enters the ordinary menu loop.

Consequently A/X/Y and the old stack need not be restored from a freeze. Keep $ba as the selected active device. A clean replacement should enter with CLD, standard CPU DDR $00=$2f, $01=$36 and interrupts controlled. Preserve the explicit original bootstrap keyboard settings $028a=$40 and $0291=$80; the observed native handoff has those values. Native CPU registers report DDR $2f and port $36 even though RAM-bank reads of $0000/$0001 do not represent the processor-port registers.

## Low-memory reservation

The static audit supports using $0800-$0aff for future gate code/state after handoff. The original bootstrap there is dead following JMP $801e. The core replaces $0400-$06ff with music and uses $0700-$0706 plus save buffers extending through $07a6 for game state. No executable absolute reference into $0800-$0aff was identified; apparent linear-disassembly references occur in bitmap/table data.

An immediate $08 stored into $d3 at $b906 is not an indirect memory pointer dependency: $d2/$d3 there is a clamped numeric game coordinate queued by $23ba into a game object via $cc/$cd. It does not read or write RAM $0800.

This reservation remains a static conclusion. Native watchpoints over $0800-$0aff through menus, singles/doubles and save/load should verify that future gate code does not collide with a delayed indirect access. Intended new gate accesses must be distinguished from game accesses. No hardware qualification or full-game absence-of-checks claim is made.

## Reproduction

Run python tools/analyze_protection.py from the checkout. It preserves all inputs and writes mapped bootstrap, drive and core-entry disassemblies plus startup-map.json. The listings use known code entry points; drive bytes beyond its executable portion also contain receive lookup data and should not be interpreted as a linear code path.
