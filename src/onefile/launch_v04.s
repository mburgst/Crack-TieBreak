; Tie Break onefile v04: last launch step at $0600, after the core is unpacked.
; Installs the in-game keys, then enters the game where v03 did. The game itself
; overwrites this page with its sound code.
.setcpu "6502"
.segment "CODE"
.org $0600
.include "build/onefile-v04/ingame-api.inc"
launch_start:
        ldx #0
:       lda switch_image,x
        sta ingame_start,x
        inx
        cpx #ingame_end-ingame_start
        bne :-
        ldx #8
:       lda call_site,x
        sta $affa,x
        dex
        bpl :-
        jmp $801e
call_site:
        jsr referee_keys
        nop
        nop
        nop
        nop
        nop
        nop
switch_image: .incbin "build/onefile-v04/ingame.bin"
launch_end:
.assert launch_end <= $0700, error, "Launch step reaches the final launcher"
