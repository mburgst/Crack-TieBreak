// Independently derived from the accepted PAL original's resident scoring code.
// First part of the resident runtime at $0900, in front of the timing and save hooks.
// ABI: $0af1 / $0af2 = 0 off, 1 player/team 1, 2 player/team 2.
//      $0af3 = 0 default, 1..3 sets required to win a match.
// The original five-set results table cannot safely represent first-to-4..6.

* = $0900
hook_point:
        php
        lda $0af1
        beq !original+
        sec
        sbc #1
        eor $b97d               // player 1's physical court side
        sta $b18f              // winner in original physical-side convention
!original:
        plp
        lda $b18f              // displaced instruction; preserves off behavior
        rts

// Called only when the original code has finished a set.  Exchange that set's
// two game totals if the requested player lost it, before the original code
// recounts completed sets and decides whether the match has ended.
hook_set:
        php
        pha
        txa
        pha
        tya
        pha
        lda $0af2
        beq !done+
        cmp #3
        bcs !done+
        sec
        sbc #1
        sta trainer_side
        lda $b306              // original one-based current set number, 1..5
        asl
        sec
        sbc #2                 // two game totals per set
        ora trainer_side
        tax
        eor #1
        tay
        lda $b2fc,x
        cmp $b2fc,y
        bcs !done+
        pha
        lda $b2fc,y
        sta $b2fc,x
        pla
        sta $b2fc,y
!done:
        pla
        tay
        pla
        tax
        pla
        plp
        inc $b306              // displaced instruction and original final N/Z
        rts

hook_match:
        jsr $b195              // displaced original match-state initializer
        php
        pha
        lda $0af3
        beq !done+
        cmp #4
        bcs !done+
        sta $4b                // completed sets required to win
!done:
        pla
        plp
        rts

trainer_side:
        .byte 0
trainer_hooks_end:
