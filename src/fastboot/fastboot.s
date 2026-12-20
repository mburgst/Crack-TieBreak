; Fast boot for a one-file release. ca65 source, linked with Krill's resident
; and installer (loader by Krill, r194). No game bytes are included.
;
; LOAD"*",8,1 / RUN loads this small file through the normal KERNAL. It moves
; Krill's resident and this boot code to $C000, runs the installer in place
; (the one-file load later overwrites it), installs Krill (native 1541-compatible
; drive code, KERNAL fallback for every other device), loads the unchanged
; one-file PRG to its own load address, uninstalls the drive code so the
; game's own KERNAL disk I/O sees a normal drive, and jumps to the one-file's
; BASIC SYS address with the memory configuration it gets after RUN.
;
; Build-time symbols: ENTRY (SYS address of the one-file), MAINNAME (string).

.setcpu "6502"
.include "loader.inc"
.include "fastboot_config.inc"   ; generated: ENTRY, MAINNAME

.import install, loadraw, uninstall

.import __DISKIO_LOAD__, __DISKIO_RUN__, __DISKIO_SIZE__, __BOOTHI_SIZE__
HIGH_PAGES = (__DISKIO_SIZE__ + __BOOTHI_SIZE__ + 255) / 256

.segment "LOADADDR"
            .word $0801

.segment "STARTUP"
            ; 10 SYS2061
            .word basic_end, 10
            .byte $9e, "2061", 0
basic_end:  .word 0
start:      sei
            ldx #0
            ldy #<HIGH_PAGES
copy:       lda __DISKIO_LOAD__,x   ; resident + boot code -> $C000
copy_dst:   sta __DISKIO_RUN__,x
            inx
            bne copy
            inc copy+2
            inc copy_dst+2
            dey
            bne copy
            jmp boot                ; installer runs where it was loaded

.segment "BOOTHI"
boot:       ldx #$ff
            txs
            jsr install             ; KERNAL visible, clears I
            bcc native
            cmp #diskio::status::DEVICE_INCOMPATIBLE
            beq load
            cmp #diskio::status::TOO_MANY_DEVICES
            beq load
            bne fail
native:     inc native_flag
load:       ldx #<mainname
            ldy #>mainname
            jsr loadraw
            bcs fail
            lda native_flag
            beq start_game
            jsr uninstall
start_game: sei
            ldx #$ff
            txs
            cli
            jmp ENTRY

fail:       pha
            cli
            ldx #0
msg:        lda message,x
            beq msg_end
            jsr $ffd2
            inx
            bne msg
msg_end:    pla
            jsr hexout
            lda #13
            jsr $ffd2
            jmp ($a002)             ; BASIC warm start
hexout:     pha
            lsr
            lsr
            lsr
            lsr
            jsr nibble
            pla
            and #$0f
nibble:     ora #$30
            cmp #$3a
            bcc :+
            adc #6
:           jmp $ffd2

native_flag: .byte 0
message:    .byte 13, "fastboot load error $", 0   ; ca65 c64 charmap: lower ASCII -> $41-$5A
mainname:   MAINNAME
            .byte 0
