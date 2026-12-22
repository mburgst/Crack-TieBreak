.setcpu "6502"
.segment "CODE"
.org $07ff
.include "build/onefile-v02/constants.inc"
.include "build/onefile-v04/launch-api.inc"
.include "build/onefile-v04/menu/trainer-menu.inc"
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
    ldx #ENGINE_V04_BYTES/256
    lda #ENGINE_V04_BYTES .mod 256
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
    ldx #ENGINE_V04_BYTES/256
    lda #ENGINE_V04_BYTES .mod 256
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
    ; TrainerMenuKit menu (built once, then only changed cells are
    ; rewritten in the border). The packed menu image is copied to TM_BASE;
    ; the option ABI $0AF0-$0AF4 is loaded into the menu before every entry
    ; and written back by the menu's store list on exit.
    ldx #0
:   lda menu_image,x
    sta TM_BASE,x
    lda menu_image+$100,x
    sta TM_BASE+$100,x
    lda menu_image+$200,x
    sta TM_BASE+$200,x
    lda menu_image+$300,x
    sta TM_BASE+$300,x
    lda menu_image+$400,x
    sta TM_BASE+$400,x
    lda menu_image+$500,x
    sta TM_BASE+$500,x
    lda menu_image+$600,x
    sta TM_BASE+$600,x
    lda menu_image+$700,x
    sta TM_BASE+$700,x
    lda menu_image+$800,x
    sta TM_BASE+$800,x
    lda menu_image+$900,x
    sta TM_BASE+$900,x
    lda menu_image+$a00,x
    sta TM_BASE+$a00,x
    lda menu_image+$b00,x
    sta TM_BASE+$b00,x
    inx
    bne :-
    lda #1
    sta $0af5
menu_enter:
    lda $0af1
    sta TM_VAL_POINT
    lda $0af2
    sta TM_VAL_SET
    lda $0af3
    sta TM_VAL_SETS
    lda $0af0
    sta TM_VAL_DEVICE
    lda $0af4
    sta TM_VAL_SYSTEM
    jsr TM_RESUME
    cmp #TM_RET_DOCS
    bne menu_play
menu_docs:
    jsr docs_reader
    cmp #1
    beq menu_play
    jmp menu_enter
menu_play:
    jsr disable_interrupts
    lda #0
    sta $d011
    sta $d015
    jmp stage_payloads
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
.include "src/onefile/docs_reader.inc"
.include "build/onefile-v02/docs_pages.inc"
engine_image: .incbin "build/onefile-v04/engine.bin"
packed_core: .incbin "build/onefile-v02/core.dali",2
packed_title: .incbin "build/onefile-v02/title.dali",2
menu_image: .incbin "build/onefile-v04/menu/trainer-menu.bin"
menu_image_end:
.assert menu_image_end-menu_image <= $0c00, error, "Menu copy loop covers 12 pages"
.assert TM_END <= $d000, error, "Menu must end below I/O"
.assert * < $d000, error, "PRG would load through I/O registers"
