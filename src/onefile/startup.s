.setcpu "6502"
.segment "CODE"
.org $07ff
.include "build/onefile-v02/constants.inc"
.word $0801
.word basic_end
.word 10
.byte $9e,"4096",0
basic_end: .word 0
.res $0820-*,0
stage_payloads:
    sei
    lda #$34
    sta $01
    lda #<engine_image
    sta $fb
    lda #>engine_image
    sta $fc
    lda #0
    sta $fd
    lda #$e0
    sta $fe
    ldx #ENGINE_BYTES/256
    lda #ENGINE_BYTES .mod 256
    jsr stage_copy
    lda #<packed_core
    sta $fb
    lda #>packed_core
    sta $fc
    lda #0
    sta $fd
    lda #$0b
    sta $fe
    ldx #CORE_PACKED_BYTES/256
    lda #CORE_PACKED_BYTES .mod 256
    jsr stage_copy
    lda #<packed_title
    sta $fb
    lda #>packed_title
    sta $fc
    lda #0
    sta $fd
    lda #$60
    sta $fe
    ldx #TITLE_PACKED_BYTES/256
    lda #TITLE_PACKED_BYTES .mod 256
    jsr stage_copy
    lda #0
    sta $fb
    lda #$e0
    sta $fc
    lda #0
    sta $fd
    lda #$95
    sta $fe
    ldx #ENGINE_BYTES/256
    lda #ENGINE_BYTES .mod 256
    jsr stage_copy
    jmp $9500
stage_copy:
    sta $f9
    ldy #0
    cpx #0
    beq stage_tail
stage_page:
    lda ($fb),y
    sta ($fd),y
    iny
    bne stage_page
    inc $fc
    inc $fe
    dex
    bne stage_page
stage_tail:
    cpy $f9
    beq :+
    lda ($fb),y
    sta ($fd),y
    iny
    bne stage_tail
:
    rts
.assert * <= $0af0, error, "Staging code collides with option ABI"
.res $0af0-*,0
.byte 8,0,0,0,0,0,0,0
.res $1000-*,0
start:
    sei
    cld
    lda #$37
    sta $01
    lda #$2f
    sta $00
    jsr disable_interrupts
    lda #$36
    sta $01
    jsr $ff81
    jsr disable_interrupts
    lda #0
    sta $0af1
    sta $0af2
    sta $0af3
    sta $0af5
    sta $0af8
    lda $ba
    cmp #8
    bcc default_device
    cmp #31
    bcc store_device
default_device:
    lda #8
store_device:
    sta $0af0
    sta $ba
    jsr detect_system
startup_menu:
    lda #0
    sta $d020
    sta $d021
    lda #14
    sta $0286
    ldx #<menu_text
    ldy #>menu_text
    jsr print_string
    lda $0af4
    beq :+
    ldx #<ntsc_text
    ldy #>ntsc_text
    bne :++
:
    ldx #<pal_text
    ldy #>pal_text
:
    jsr print_string
    ldx #<drive_text
    ldy #>drive_text
    jsr print_string
    lda $0af0
    jsr print_decimal
    ldx #<point_text
    ldy #>point_text
    jsr print_string
    lda $0af1
    jsr print_option
    ldx #<set_text
    ldy #>set_text
    jsr print_string
    lda $0af2
    jsr print_option
    ldx #<match_text
    ldy #>match_text
    jsr print_string
    lda $0af3
    bne :+
    ldx #<default_text
    ldy #>default_text
    jsr print_string
    jmp menu_footer
:
    jsr print_decimal
menu_footer:
    ldx #<footer_text
    ldy #>footer_text
    jsr print_string
    lda #1
    sta $0af5
menu_poll:
    jsr read_key
    cmp #'D'
    beq menu_docs
    cmp #'P'
    beq menu_play
    cmp #13
    beq menu_play
    cmp #' '
    beq menu_play
    cmp #'V'
    beq menu_device
    cmp #'1'
    bcc menu_poll
    cmp #'4'
    bcs menu_poll
    sec
    sbc #'1'
    tax
    inc $0af1,x
    lda $0af1,x
    cpx #2
    beq :+
    cmp #3
    bcc menu_redraw
    bcs :++
:
    cmp #4
    bcc menu_redraw
:
    lda #0
    sta $0af1,x
menu_redraw:
    jmp startup_menu
menu_device:
    inc $0af0
    lda $0af0
    cmp #31
    bcc :+
    lda #8
    sta $0af0
:
    sta $ba
    jmp startup_menu
menu_docs:
    jsr docs_reader
    cmp #1
    beq menu_play
    jmp startup_menu
menu_play:
    jsr disable_interrupts
    lda #0
    sta $d011
    sta $d015
    jmp stage_payloads
read_key:
:
    bit $d011
    bpl :-
:
    bit $d011
    bmi :-
    jsr $ff9f
    jmp $ffe4
print_string:
    stx $fb
    sty $fc
    ldy #0
:
    lda ($fb),y
    beq :+
    jsr $ffd2
    inc $fb
    bne :-
    inc $fc
    jmp :-
:
    rts
print_option:
    bne :+
    ldx #<off_text
    ldy #>off_text
    jmp print_string
:
    pha
    ldx #<team_text
    ldy #>team_text
    jsr print_string
    pla
print_decimal:
    ldx #'0'
:
    cmp #10
    bcc :+
    sec
    sbc #10
    inx
    bne :-
:
    pha
    txa
    cmp #'0'
    beq :+
    jsr $ffd2
:
    pla
    clc
    adc #'0'
    jmp $ffd2
detect_system:
:
    bit $d011
    bpl :-
    lda #0
    sta raster_max
:
    lda $d012
    cmp raster_max
    bcc :+
    sta raster_max
:
    bit $d011
    bmi :--
    ldx raster_max
    lda #0
    cpx #20
    bcs :+
    lda #1
    cpx #6
    bcs :+
    lda #2
:
    sta $0af4
    rts
disable_interrupts:
    sei
    lda #$7f
    sta $dc0d
    sta $dd0d
    lda $dc0d
    lda $dd0d
    lda #0
    sta $d01a
    lda $d019
    sta $d019
    rts
raster_max: .byte 0
menu_text: .byte 147,13,"     TIE BREAK - ONEFILE V02",13,13,"       STARBYTE / OCEAN 1990",13,13,"P  PLAY GAME",13,13,"D  READ GAME INSTRUCTIONS",13,13,"SYSTEM: ",0
pal_text: .asciiz "PAL"
ntsc_text: .asciiz "NTSC"
drive_text: .byte "   SAVE DEVICE: ",0
point_text: .byte 13,13,"1  NEVER LOSE A POINT: ",0
set_text: .byte 13,13,"2  WIN EVERY SET:      ",0
match_text: .byte 13,13,"3  SETS TO WIN:        ",0
off_text: .asciiz "OFF"
team_text: .asciiz "TEAM "
default_text: .asciiz "DEFAULT"
footer_text: .byte 13,13,"V  CHANGE SAVE DEVICE (8-30)",13,13,"RETURN/SPACE ALSO STARTS THE GAME",0
.include "src/onefile/docs_reader.inc"
.include "build/onefile-v02/docs_pages.inc"
engine_image: .incbin "build/onefile-v02/engine.bin"
packed_core: .incbin "build/onefile-v02/core.dali",2
packed_title: .incbin "build/onefile-v02/title.dali",2
.assert * < $d000, error, "PRG would load through I/O registers"
