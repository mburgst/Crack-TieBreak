; v04 of engine.s: adds the in-game key installer (launch_v04.s), else identical.
.setcpu "6502"
.segment "CODE"
.org $9500
.include "build/onefile-v02/constants.inc"
.include "build/onefile-v04/launch-api.inc"
.macro copy source,destination,count
    lda #<source
    sta $fb
    lda #>source
    sta $fc
    lda #<destination
    sta $fd
    lda #>destination
    sta $fe
    ldx #count/256
    lda #count .mod 256
    jsr engine_copy
.endmacro
engine_start:
    sei
    cld
    lda #$34
    sta $01
    copy decoder_image,$0400,DECODER_BYTES
    ldx #<$6000
    ldy #>$6000
    jsr DALI_MEMORY_UNPACK
    copy $a000,$8000,$14d0
    lda #$35
    sta $01
    copy $c400,$d800,1000
    lda $0af4
    beq :+
    copy ntsc_notes,$80d9,190
:
    lda #0
    sta title_key
    sta title_phase_lo
    sta title_phase_hi
    sta $dd00
    sta $d020
    sta $d015
    lda #TITLE_BACKGROUND
    sta $d021
    lda #$09
    sta $d018
    lda #$18
    sta $d016
    lda #0
    jsr $8000
    lda #<title_irq
    sta $fffe
    lda #>title_irq
    sta $ffff
    lda #30
    sta $d012
    lda #$3b
    sta $d011
    lda $d019
    sta $d019
    lda #1
    sta $d01a
    lda #2
    sta $0af5
    cli
title_wait:
    lda title_key
    beq title_wait
    sei
    lda #0
    sta $d01a
    sta $d011
    lda $d019
    sta $d019
    lda #$ff
    jsr $8000
    lda #0
    sta $d418
    copy decoder_image,$0400,DECODER_BYTES
    copy runtime_image,$0900,RUNTIME_BYTES
    copy final_image,$0700,FINAL_BYTES
    copy launch_image,$0600,LAUNCH_BYTES
    lda #<$0600                 ; v04: the launcher's JMP $801E goes through launch_v04.s
    sta FINAL_EXIT+1
    lda #>$0600
    sta FINAL_EXIT+2
    jmp $0700
title_irq:
    pha
    txa
    pha
    tya
    pha
    cld
    lda $d019
    sta $d019
    lda #$36
    sta $01
    jsr $ff9f
    jsr $ffe4
    sta title_key
    lda #$35
    sta $01
    lda $0af4
    beq title_tick
    clc
    cmp #2
    beq title_old_tick
    lda title_phase_lo
    adc #$7c
    sta title_phase_lo
    lda title_phase_hi
    adc #$d6
    sta title_phase_hi
    bcc title_tick_end
    bcs title_tick
title_old_tick:
    clc
    lda title_phase_lo
    adc #$62
    sta title_phase_lo
    lda title_phase_hi
    adc #$d2
    sta title_phase_hi
    bcc title_tick_end
title_tick:
    jsr $8003
title_tick_end:
    pla
    tay
    pla
    tax
    pla
    rti
engine_copy:
    sta $f9
    ldy #0
    cpx #0
    beq engine_copy_tail
engine_copy_page:
    lda ($fb),y
    sta ($fd),y
    iny
    bne engine_copy_page
    inc $fc
    inc $fe
    dex
    bne engine_copy_page
engine_copy_tail:
    cpy $f9
    beq :+
    lda ($fb),y
    sta ($fd),y
    iny
    bne engine_copy_tail
:
    rts
title_key: .byte 0
title_phase_lo: .byte 0
title_phase_hi: .byte 0
ntsc_notes: .incbin "build/onefile-v02/ntsc-notes.bin"
decoder_image: .incbin "build/onefile-v02/decoder.bin"
runtime_image: .incbin "build/onefile-v02/runtime.bin"
final_image: .incbin "build/onefile-v02/final.bin"
launch_image: .incbin "build/onefile-v04/launch.bin"
.assert * <= $a000, error, "Title engine exceeds safe high-RAM gap"
