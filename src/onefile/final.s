.setcpu "6502"
.segment "CODE"
.org $0700
.include "build/onefile-v02/constants.inc"
.include "build/onefile-v02/runtime-api.inc"
final_start:
    sei
    cld
    lda #$35
    sta $01
    lda #<$0b00
    sta $fb
    lda #>$0b00
    sta $fc
    lda #<CORE_PACKED_ADDRESS
    sta $fd
    lda #>CORE_PACKED_ADDRESS
    sta $fe
    ldx #CORE_PACKED_BYTES/256
    lda #CORE_PACKED_BYTES .mod 256
    jsr final_copy
    ldx #<CORE_PACKED_ADDRESS
    ldy #>CORE_PACKED_ADDRESS
    jsr DALI_MEMORY_UNPACK_INPLACE
    lda $0af4
    beq final_enter
    ldx #0
final_patch_next:
    lda final_ntsc_patches,x
    sta $fb
    inx
    lda final_ntsc_patches,x
    inx
    cmp #0
    beq final_enter
    sta $fc
    lda final_ntsc_patches,x
    sta $f8
    inx
    ldy #0
final_patch_byte:
    lda final_ntsc_patches,x
    sta ($fb),y
    inx
    iny
    cpy $f8
    bne final_patch_byte
    jmp final_patch_next
final_enter:
    lda $0af0
    sta $ba
    lda #0
    sta $0af6
    sta $0af7
    lda #$40
    sta $028a
    lda #$80
    sta $0291
    lda #$2f
    sta $00
    lda #$36
    sta $01
    lda #4
    sta $0af5
    jmp $801e
final_copy:
    sta $f9
    ldy #0
    cpx #0
    beq final_copy_tail
final_copy_page:
    lda ($fb),y
    sta ($fd),y
    iny
    bne final_copy_page
    inc $fc
    inc $fe
    dex
    bne final_copy_page
final_copy_tail:
    cpy $f9
    beq :+
    lda ($fb),y
    sta ($fd),y
    iny
    bne final_copy_tail
:
    rts
final_ntsc_patches:
.incbin "build/onefile-v02/ntsc-patches.bin"
.assert * <= $08a8, error, "Final launcher collides with drive-status helper"
.res $08a8-*,0
.incbin "build/onefile-v02/save-dos-status.bin"
.assert * <= $0900, error, "Final launcher exceeds temporary low-RAM reservation"
