; Startup-only convenience macros for the normal-DOS Krill/Dali loader.
; ca65 syntax. Include generated build/loader/loadersymbols.inc before this.
; Call installation from RAM visible with $01=$37 (e.g. $0800-$0aff), never
; from banked-out RAM at $a000-$bfff or $e000-$ffff. Disables all IRQ sources
; and the display. Copy/entry code must remain outside loaded game ranges.
; image is the address of the resident payload (its PRG header excluded).
; Error target receives carry set and A as returned by install.
.macro STARTUP_LOADER_INSTALL image, resident_bytes, error_target, status_address
    sei
    cld
    lda #$37
    sta $01
    lda #$7f
    sta $dc0d
    sta $dd0d
    lda #0
    sta $d01a
    sta $d011
    lda $dc0d
    lda $dd0d
    lda $ba
    pha
    jsr install
    .ifnblank status_address
        sta status_address
    .endif
    tax
    pla
    sta $ba
    txa
    bcc :+
    jmp error_target
:
    ; KERNAL installer can overwrite $0200-$03ff. Relocate only afterwards.
    lda #<image
    sta $fb
    lda #>image
    sta $fc
    lda #<loadraw
    sta $fd
    lda #>loadraw
    sta $fe
    ldy #0
    .if resident_bytes / 256
        ldx #resident_bytes / 256
    :
        lda ($fb),y
        sta ($fd),y
        iny
        bne :-
        inc $fc
        inc $fe
        dex
        bne :-
    .endif
    .if resident_bytes .mod 256
    :
        lda ($fb),y
        sta ($fd),y
        iny
        cpy #resident_bytes .mod 256
        bne :-
    .endif
    ; Both native decoder and fallback need RAM reads in packed source range.
    ; Fallback maps ROM for its KERNAL calls and restores this configuration.
    lda #$35
    sta $01
.endmacro

; Filename bytes must exactly match PETSCII directory bytes, maximum 16,
; followed by zero. Each call returns carry set on error, A = loader status.
.macro STARTUP_LOAD_RAW filename
    ldx #<filename
    ldy #>filename
    jsr loadraw
.endmacro

.macro STARTUP_LOAD_DALI filename
    ldx #<filename
    ldy #>filename
    jsr loadcompd
.endmacro

; Call before restoring game state and entering the game/KERNAL SAVE code.
; saved_device is an address, not an immediate constant. Remains at $01=$35.
.macro STARTUP_LOADER_FINISH saved_device
    jsr uninstall
    lda saved_device
    sta $ba
.endmacro
