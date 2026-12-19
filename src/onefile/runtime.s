.setcpu "6502"
.segment "CODE"
.org $0900
.include "src/release/trainer_hooks.inc"
detected_system = $0af4
tick_phase_lo = $0af6
tick_phase_hi = $0af7
ntsc_accept_tick:
    clc
    lda detected_system
    cmp #2
    beq old_ntsc_tick
    lda tick_phase_lo
    adc #$7c
    sta tick_phase_lo
    lda tick_phase_hi
    adc #$d6
    sta tick_phase_hi
    rts
old_ntsc_tick:
    clc
    lda tick_phase_lo
    adc #$62
    sta tick_phase_lo
    lda tick_phase_hi
    adc #$d2
    sta tick_phase_hi
    rts
ntsc_menu_tick:
    jsr ntsc_accept_tick
    bcc :+
    jsr $2a03
    jsr $c4d1
    inc $9b0e
:
    rts
ntsc_game_tick:
    jsr ntsc_accept_tick
    bcc :+
    inc $9b0d
    inc $9b0e
:
    rts
.assert * <= $09c0, error, "Timing hooks collide with save helpers"
.res $09c0-*,0
.incbin "build/onefile-v02/save-common.bin"
.assert * <= $0af0, error, "Runtime collides with option ABI"
