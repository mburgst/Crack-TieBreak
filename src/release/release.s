; Our normal-DOS Tie Break startup. Game bytes remain in separate packed files.
; Loader by Krill. All trainer hooks are independently derived from our base.
.include "build/loader/loadersymbols.inc"
selected_device = $0af0
option_points = $0af1
option_sets = $0af2
option_match_sets = $0af3
detected_system = $0af4
release_state = $0af5
tick_phase_lo = $0af6
tick_phase_hi = $0af7
.segment "CODE"
.org $07ff
.word $0801
.word basic_end
.word 10
.byte $9e,"12288",0
basic_end: .word 0
.res $0820-*
launch_core:
    sei
    lda #3
    sta release_state
    lda #0
    sta $d011
    sta $d01a
    sta tick_phase_lo
    sta tick_phase_hi
    ldx #<game_pal_name
    ldy #>game_pal_name
    lda detected_system
    beq :+
    ldx #<game_ntsc_name
    ldy #>game_ntsc_name
:
    lda #$35
    sta $01
    jsr loadcompd
    bcs load_failed
    jsr uninstall
    lda selected_device
    sta $ba
    lda #$40
    sta $028a
    lda #$80
    sta $0291
    lda #$2f
    sta $00
    lda #$36
    sta $01
    cld
    lda #4
    sta release_state
    jmp $801e
load_failed:
    sta $0aff
    lda #$02
    sta $d020
    jmp load_failed_halt
load_failed_halt: jmp load_failed_halt
game_pal_name: .asciiz "GAMEP"
game_ntsc_name: .asciiz "GAMEN"
.assert * <= $0900, error, "Final loader stage exceeds reserved block"
.res $0900-*
.include "src/release/trainer_hooks.inc"
; Both raster phases keep running on every physical NTSC field. Only the
; animation/frame counters and menu music/RNG consume PAL-rate logical ticks.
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
.assert * <= $0af0, error, "Runtime hooks exceed reserved low RAM"
.res $0af0-*
.byte 8,0,0,0,0,0,0,0
.res $1000-*
.incbin "build/loader/install-c64.prg",2
resident_image:
.incbin "build/loader/loader-c64.prg",2
.assert * <= $3000, error, "Installer/resident source collides with startup"
.res $3000-*
start:
    sei
    cld
    lda #$37
    sta $01
    lda $ba
    cmp #8
    bcs :+
    lda #8
:
    sta selected_device
    sta $ba
    lda #0
    sta option_points
    sta option_sets
    sta option_match_sets
    sta release_state
    sta title_key
    sta title_phase_lo
    sta title_phase_hi
    jsr detect_system
    jsr disable_interrupts
    lda #0
    sta $d011
    jsr install
    bcc :+
    jmp fatal_error
:
    jsr copy_resident
    ldx #<title_pal_name
    ldy #>title_pal_name
    lda detected_system
    beq :+
    ldx #<title_ntsc_name
    ldy #>title_ntsc_name
:
    jsr loadcompd
    bcc :+
    jmp fatal_error
:
    jsr show_original_title
    lda #$36
    sta $01
    jsr $ff81
    jsr disable_interrupts
    lda #3
    sta $dd00
    lda #$14
    sta $d018
    lda #$08
    sta $d016
    lda #$1b
    sta $d011
    lda #0
    sta $d015
    sta $d020
    sta $d021
    lda #1
    sta release_state
    jsr draw_menu
menu_poll:
    jsr $ff9f
    jsr $ffe4
    cmp #'1'
    bne :+
    inc option_points
    lda option_points
    cmp #3
    bcc menu_changed
    lda #0
    sta option_points
    beq menu_changed
:
    cmp #'2'
    bne :+
    inc option_sets
    lda option_sets
    cmp #3
    bcc menu_changed
    lda #0
    sta option_sets
    beq menu_changed
:
    cmp #'3'
    bne :+
    inc option_match_sets
    lda option_match_sets
    cmp #4
    bcc menu_changed
    lda #0
    sta option_match_sets
    beq menu_changed
:
    cmp #13
    beq menu_launch
    cmp #' '
    beq menu_launch
    lda $dc00
    and #$10
    beq menu_launch
    lda $dc01
    and #$10
    beq menu_launch
    jmp menu_poll
menu_changed:
    jsr draw_menu
    jmp menu_poll
menu_launch:
    sei
    lda #0
    sta $d011
    sta $d015
    sta $d01a
    lda #$37
    sta $01
    jsr copy_resident
    jmp launch_core

detect_system:
    ; Retain the last low raster byte while raster bit 8 is set.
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
    sta detected_system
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
copy_resident:
    lda #<resident_image
    sta $fb
    lda #>resident_image
    sta $fc
    lda #0
    sta $fd
    lda #4
    sta $fe
    ldx #RESIDENT_BYTES/256
    lda #RESIDENT_BYTES .mod 256
    jmp copy_block
copy_block:
    sta $f9
    ldy #0
    cpx #0
    beq copy_tail
copy_pages:
    lda ($fb),y
    sta ($fd),y
    iny
    bne copy_pages
    inc $fc
    inc $fe
    dex
    bne copy_pages
copy_tail:
    cpy $f9
    beq copy_done
    lda ($fb),y
    sta ($fd),y
    iny
    bne copy_tail
copy_done:
    rts

show_original_title:
    lda #$35
    sta $01
    lda #<$5002
    sta $fb
    lda #>$5002
    sta $fc
    lda #<$e000
    sta $fd
    lda #>$e000
    sta $fe
    ldx #$1f
    lda #$40
    jsr copy_block
    lda #<$6f42
    sta $fb
    lda #>$6f42
    sta $fc
    lda #0
    sta $fd
    lda #$c0
    sta $fe
    ldx #3
    lda #$e8
    jsr copy_block
    lda #<$732a
    sta $fb
    lda #>$732a
    sta $fc
    lda #0
    sta $fd
    lda #$d8
    sta $fe
    ldx #3
    lda #$e8
    jsr copy_block
    lda #0
    sta $dd00
    sta $d020
    sta $d015
    lda $7712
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
    sta release_state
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
    rts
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
    lda detected_system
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

draw_menu:
    lda #147
    jsr $ffd2
    ldx #<menu_header
    ldy #>menu_header
    jsr print_string
    ldx #<pal_text
    ldy #>pal_text
    lda detected_system
    beq :+
    ldx #<ntsc_text
    ldy #>ntsc_text
:
    jsr print_string
    ldx #<device_text
    ldy #>device_text
    jsr print_string
    lda selected_device
    ldx #'0'
device_tens:
    cmp #10
    bcc device_digits
    sec
    sbc #10
    inx
    bne device_tens
device_digits:
    pha
    txa
    cmp #'0'
    beq :+
    jsr $ffd2
:
    pla
    clc
    adc #'0'
    jsr $ffd2
    ldx #<point_text
    ldy #>point_text
    jsr print_string
    lda option_points
    jsr print_player_option
    ldx #<set_text
    ldy #>set_text
    jsr print_string
    lda option_sets
    jsr print_player_option
    ldx #<match_text
    ldy #>match_text
    jsr print_string
    lda option_match_sets
    bne :+
    ldx #<default_text
    ldy #>default_text
    jsr print_string
    jmp print_footer
:
    clc
    adc #'0'
    jsr $ffd2
print_footer:
    ldx #<menu_footer
    ldy #>menu_footer
    jmp print_string
print_player_option:
    beq print_off
    pha
    ldx #<player_text
    ldy #>player_text
    jsr print_string
    pla
    clc
    adc #'0'
    jmp $ffd2
print_off:
    ldx #<off_text
    ldy #>off_text
    jmp print_string
print_string:
    stx $fb
    sty $fc
    ldy #0
:
    lda ($fb),y
    beq :+
    tya
    pha
    lda ($fb),y
    jsr $ffd2
    pla
    tay
    iny
    bne :-
:
    rts
fatal_error:
    sta $0aff
    lda #$36
    sta $01
    jsr $ff81
    ldx #<error_text
    ldy #>error_text
    jsr print_string
    jmp load_failed_halt

title_pal_name: .asciiz "TITLEP"
title_ntsc_name: .asciiz "TITLEN"
title_key: .byte 0
title_phase_lo: .byte 0
title_phase_hi: .byte 0
raster_max: .byte 0
menu_header: .byte 5,13,"       TIE BREAK - OUR VERSION",13,13,"       STARBYTE / OCEAN 1990",13,13,"SYSTEM: ",0
pal_text: .asciiz "PAL"
ntsc_text: .asciiz "NTSC"
device_text: .byte "    DRIVE: ",0
point_text: .byte 13,13,13,"1  NEVER LOSE A POINT: ",0
set_text: .byte 13,13,"2  WIN EVERY SET:      ",0
match_text: .byte 13,13,"3  SETS TO WIN:        ",0
off_text: .asciiz "OFF"
player_text: .asciiz "PLAYER "
default_text: .asciiz "DEFAULT"
menu_footer: .byte 13,13,13,"   PRESS 1-3 TO CHANGE YOUR OPTIONS",13,13,"       RETURN / SPACE / FIRE",13,13,"        LOADER BY KRILL",0
error_text: .byte 147,13,"DISK LOAD FAILED. CHECK DISK AND DRIVE.",13,"RESET AND LOAD AGAIN.",0
.assert * < $5000, error, "Startup collides with title data"
