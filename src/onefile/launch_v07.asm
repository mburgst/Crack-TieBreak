// Tie Break onefile v05: last launch step at $0600, after the core is unpacked.
// Installs the in-game keys, then enters the game where v03 did. The game itself
// overwrites this page with its sound code.
* = $0600
#import "build/onefile-v07/ingame-api.asm"
launch_start:
        ldx #0
!:      lda switch_image,x
        sta ingame_start,x
        inx
        cpx #ingame_end-ingame_start
        bne !-
        ldx #8
!:      lda call_site,x
        sta $affa,x
        dex
        bpl !-
        jmp $801e
call_site:
        jsr referee_keys
        nop
        nop
        nop
        nop
        nop
        nop
switch_image: .import binary "build/onefile-v07/ingame.bin"
launch_end:
.errorif launch_end > $0700, "Launch step reaches the final launcher"
