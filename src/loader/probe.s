; Synthetic data integrity fixture only. Contains no game code or assets.
.include "build/loader/loadersymbols.inc"
.include "src/loader/startup_api.inc"
.segment "CODE"
.org $07ff
.word $0801
.word basic_end
.word 10
.byte $9e,"2061",0
basic_end: .word 0
.assert * = $080d, error, "BASIC SYS stub mismatch"
start:
    lda $ba
    sta selected_device
    STARTUP_LOADER_INSTALL resident_image, RESIDENT_BYTES, failure, install_status
.ifdef PROBE_RAW_THEN_DALI
    STARTUP_LOAD_RAW raw_filename
    sta raw_status
    bcs failure
    jmp raw_loaded
next_stage:
.endif
    STARTUP_LOAD_DALI filename
    sta load_status
    bcs failure
    STARTUP_LOADER_FINISH selected_device
    lda #$a5
    sta result
    jmp success
failure:
    sta load_status
    lda #$ff
    sta result
    jmp failed
.assert * < $0900, error, "Probe control code exceeds bootstrap space"
.res $0900 - *
success: jmp success
failed: jmp failed
.ifdef PROBE_RAW_THEN_DALI
raw_loaded: jmp next_stage
.endif
.res $0a00 - *
selected_device: .byte 0
install_status: .byte 0
load_status: .byte 0
result: .byte 0
raw_status: .byte 0
filename: .asciiz "PAYLOAD" ; Explicit PETSCII uppercase to match directory bytes
raw_filename: .asciiz "RAW"
.res $1000 - *
.incbin "build/loader/install-c64.prg", 2
resident_image:
.incbin "build/loader/loader-c64.prg", 2
