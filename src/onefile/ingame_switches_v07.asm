// Tie Break onefile v07: trainer keys during a rally. Our own code.
// Only with the menu's TRAINERS switch on ($0AF9 <> 0, new in v07).
//   F1 never lose a point: OFF -> TEAM 1 -> TEAM 2 -> OFF (same option as the menu)
//   F3 win the current point at once, for the team chosen with F1, otherwise TEAM 1
// Border flash: red off, green team 1, cyan team 2, white point.
//
// Runtime home: $2902-$29ff, the padding between the sprite helpers and the music.
// Call site: $affa, the referee task's poll of the Q key, once per frame while a
// rally or serve is running. The displaced read of row 7 is repeated last.
* = $2902
.label MASTER = $0af9           // menu TRAINERS switch, 0 = original game
.label POINT_OPTION = $0af1     // 0 off, 1/2 team; tested by hook_point at $b1b4
.label COURT_BORDER = $990c     // border colour the game itself set for the court
.label BALL_ACTIVE = $a69b
.label SERVING = $b18c          // 1 until the serve has been struck
.label ATTEMPTS = $b18d         // the rally-end code scores when this counts down to 0
.label WINNER = $b18f           // physical court side
.label PLAYER1_SIDE = $b97d
.label RALLY_END = $b017        // original: ball down, score, next serve

ingame_start:
referee_keys:
        lda MASTER
        bne !+
        jmp leave
!:
        lda flash_count
        beq !+
        dec flash_count
        bne !+
        lda COURT_BORDER
        sta $d020
!:      lda #$ff                // no row selected: anything low is the stick in port 1,
        sta $dc00               // or a row grounded by the one in port 2
        lda $dc01
        and #$30
        cmp #$30
        bne no_key
        lda #$fe
        sta $dc00
        nop
        lda $dc01
        and #$30                // F1 = bit 4 (also fire in port 1), F3 = bit 5
        tax
        lda #$ff                // look again without a row: fire pressed in between is no key
        sta $dc00
        nop
        lda $dc01
        and #$30
        cmp #$30
        bne no_key
        txa
        eor #$30
        tax
        eor last_keys
        stx last_keys
        and last_keys
        beq no_key
        and #$10
        beq want_point
        ldx POINT_OPTION
        inx
        cpx #3
        bcc !+
        ldx #0
!:      stx POINT_OPTION
        lda colours,x
        bne flash
want_point:
        lda #1
        sta point_pending
flash:  sta $d020
        lda #12
        sta flash_count
no_key: lda point_pending
        beq leave
        lda SERVING             // before the serve is struck: wait for it
        bne leave
        lda BALL_ACTIVE
        beq leave
award:  lda #0
        sta point_pending
        lda #1
        sta ATTEMPTS
        lda POINT_OPTION
        lsr                     // off or team 1 -> 0, team 2 -> 1
        eor PLAYER1_SIDE
        sta WINNER
        pla
        pla
        jmp RALLY_END
leave:  lda #$7f
        sta $dc00
        nop
        lda $dc01
        rts
colours:        .byte 2, 5, 3
last_keys:      .byte 0
flash_count:    .byte 0
point_pending:  .byte 0
ingame_end:
.errorif ingame_end > $2a00, "Switches reach into the music player"
