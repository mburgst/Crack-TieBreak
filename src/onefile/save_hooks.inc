; Onefile save/load helpers, independently derived from the selected PAL game.
; Common segment occupies $09c0-$0aef; staging buffer $07a7-$08a7.
; No game assets are loaded. Original user-selected W/A/B/C file operations stay.
; Runtime disk choice $0af0. Last result $0af8 (0 success, 1 failed load,
; KERNAL error code after SAVE). Failed loads never commit staging data.

save_buffer = $07a7
save_device = $0af0
save_result = $0af8

.segment "SAVECOMMON"
.org $09c0
io_begin:
        jsr $9734
        lda #$36
        sta $01
        jsr $c531
        jsr $ff84
        cli
        rts

io_end:
        lda #$7f
        sta $dc0d
        sta $dd0d
        sei
        lda $dc0d
        lda $dd0d
        lda #$35
        sta $01
        jsr $96e4
        jsr $c53a
        jsr $9706
        lda save_result
        beq :+
        lda #2
        sta $d020
:       rts

; SETNAM was issued by the caller. Read a PRG through a bounded channel instead
; of KERNAL LOAD: even an oversized/corrupt file cannot overwrite game/hooks.
; io_limit=0 + io_extra=1 means 257 bytes; $a6 + 0 means 166 bytes.
io_read:
        lda #1
        sta save_result
        ldx save_device
        ldy #0
        jsr $ffba
        jsr $ffc0
        bcs @close
        ldx #1
        jsr $ffc6
        bcs @close
        jsr $ffcf
        cmp io_target
        bne @close
        jsr $ffcf
        cmp io_target+1
        bne @close
        ldx #0
@byte:
        jsr $ffcf
        sta save_buffer,x
        jsr $ffb7
        sta io_status
        and #$bf
        bne @close
        inx
        cpx io_limit
        beq @last
        lda io_status
        bne @close
        jmp @byte
@last:
        lda io_extra
        beq @eof
        lda io_status
        bne @close
        jsr $ffcf
        sta save_buffer+256
        jsr $ffb7
        sta io_status
@eof:
        lda io_status
        cmp #$40
        bne @close
        lda #0
        sta save_result
@close:
        lda #1
        jsr $ffc3
        jsr $ffcc
        lda save_result
        rts

io_commit:
        lda io_target
        sta $cc
        lda io_target+1
        sta $cd
        ldy #0
@copy:
        lda save_buffer,y
        sta ($cc),y
        iny
        cpy io_limit
        bne @copy
        lda io_extra
        beq :+
        inc $cd
        lda save_buffer+256
        sta ($cc),y
:       rts

; The original tournament caller unconditionally enters a resumed bracket.
; On failure, discard this wrapper's return and return to its original caller
; (main menu), so uninitialised/previous slot data is never treated as loaded.
io_resume_guard:
        jsr $8c6c
        lda save_result
        beq :+
        pla
        pla
:       rts

io_save_status:
        jmp io_dos_status

; Native storage holds ten singles records or five doubles records. The
; original court selector has four entries and its draw stride is16/32 bytes.
io_validate_tour:
        lda save_buffer
        cmp #2
        bcs @bad
        tax
        lda save_buffer+1
        cmp #2
        bcc @bad
        cpx #0
        beq @single
        cmp #6
        bcs @bad
        bcc @size
@single:
        cmp #11
        bcs @bad
@size:
        lda save_buffer
        asl
        asl
        asl
        asl
        clc
        adc #$10
        cmp save_buffer+2
        bne @bad
        lda save_buffer+3
        cmp #4
        bcs @bad
        lda #0
        rts
@bad:   lda #1
        rts

io_target: .word 0
io_limit: .byte 0
io_extra: .byte 0
io_status: .byte 0
save_common_end:
.assert * <= $0af0, error, "Save helpers exceed reserved runtime RAM"

.segment "RANKLOAD"
.org $8557
io_rank_load:
        jsr io_begin
        lda #1
        ldx #$9f
        ldy #$85
        jsr $ffbd
        lda #$42
        sta io_target
        lda #$1e
        sta io_target+1
        lda #0
        sta io_limit
        lda #1
        sta io_extra
        jsr io_read
        bne @done
        ; Original circuit brackets have 2,4,8 or16 entries. Count 0 or an
        ; unsupported count would make the original progression unsafe.
        lda save_buffer
        cmp #2
        bcc @bad
        cmp #17
        bcs @bad
        sec
        sbc #1
        and save_buffer
        bne @bad
        jsr io_commit
        jmp io_end
@bad:   lda #1
        sta save_result
@done:  jmp io_end
rank_load_end:
.assert * <= $859d, error, "Ranking load replacement exceeds original block"

.segment "TOURLOAD"
.org $8c6c
io_tour_load:
        lda $0700
        sta $8cba
        jsr io_begin
        lda #1
        ldx #$ba
        ldy #$8c
        jsr $ffbd
        lda #1
        sta io_target
        lda #7
        sta io_target+1
        lda #$a6
        sta io_limit
        lda #0
        sta io_extra
        jsr io_read
        bne @done
        jsr io_validate_tour
        bne @bad
        jsr io_commit
        jmp io_end
@bad:   lda #1
        sta save_result
@done:  jmp io_end
tour_load_end:
.assert * <= $8cb8, error, "Tournament load replacement exceeds original block"

.segment "DOSSTATUS"
.org $08a8
; KERNAL SAVE can report carry clear even when the drive rejected a write
; (e.g. write protection). Read the standard DOS error channel afterwards.
; Both KERNAL errors and two-digit DOS errors are retained in save_result.
io_dos_status:
        cld
        jsr $ffd8
        bcs @error
        lda #0
        ldx #0
        ldy #0
        jsr $ffbd
        lda #1
        ldx save_device
        ldy #15
        jsr $ffba
        jsr $ffc0
        bcs @error
        ldx #1
        jsr $ffc6
        bcs @error
        jsr $ffcf
        sec
        sbc #'0'
        asl
        sta io_status
        asl
        asl
        clc
        adc io_status
        sta io_status
        jsr $ffcf
        sec
        sbc #'0'
        clc
        adc io_status
@error:
        sta save_result
        cmp #0
        beq :+
        lda #2
        sta $d020
:       
        lda #1
        jsr $ffc3
        jsr $ffcc
        rts
save_dos_end:
.assert * <= $0900, error, "DOS status helper exceeds buffer-adjacent RAM"
