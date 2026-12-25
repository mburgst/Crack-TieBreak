.encoding "petscii_upper"
// Resident startup reader for our newly written game guide (v06, unchanged in v07).
// Same controls as the guides of the other cracks: SPACE, CRSR right/down or
// joystick right/down = next page; CRSR left/up or joystick left/up = previous
// page (both wrap around); RETURN, D, M, RUN/STOP, left arrow or fire = back to
// the menu. Up to v05 RETURN started the game from here.
// Import docs_pages.asm separately. This source has no fixed origin.
// Entry: docs_reader. Returns A=0 for the startup menu.
// Requires standard KERNAL screen/keyboard with $01=$36 or $37, screen=$0400.
// Clobbers A/X/Y/P and $fb/$fc. Does not perform disk or serial I/O.
.const DOCS_PAGE_COUNT = 8        // pages in docs_pages.asm
docs_reader:
    lda #0
    sta docs_page
    sta $d021
    lda #6
    sta $d020
    lda #1
    sta $0286
// $d018=$14 is the normal $0400 uppercase ROM screen configuration.
    lda #$14
    sta $d018
    lda #$08
    sta $d016
    lda #$1b
    sta $d011
    lda #0
    sta $d015
    lda #$ff                    // a stick or fire still held from the menu counts as old
    sta $dc00
    lda $dc00
    and #$1f
    sta docs_joy
docs_redraw:
    lda #147
    jsr $ffd2
    ldx #<docs_heading
    ldy #>docs_heading
    jsr docs_print
    ldx docs_page
    lda docs_page_lo,x
    sta $fb
    lda docs_page_hi,x
    sta $fc
    jsr docs_print_pointer
// Footer always occupies rows 22-24, leaving the text free of wrapping.
    clc
    ldx #22
    ldy #0
    jsr $fff0
    ldx #<docs_footer
    ldy #>docs_footer
    jsr docs_print
    lda docs_page
    clc
    adc #'1'
    jsr $ffd2
    lda #'/'
    jsr $ffd2
    lda #'0'+DOCS_PAGE_COUNT
    jsr $ffd2
docs_poll:
    jsr docs_key
    ldx #docs_keys_end-docs_keys-1
!:  cmp docs_keys,x
    beq docs_found
    dex
    bpl !-
    bmi docs_poll
docs_found:
    cpx #docs_keys_back-docs_keys
    bcc docs_menu
    cpx #docs_keys_next-docs_keys
    bcc docs_previous
docs_next:
    ldx docs_page
    inx
    cpx #DOCS_PAGE_COUNT
    bcc docs_turn
    ldx #0
    beq docs_turn
docs_previous:
    ldx docs_page
    dex
    bpl docs_turn
    ldx #DOCS_PAGE_COUNT-1
docs_turn:
    stx docs_page
    jmp docs_redraw
docs_menu:
    lda #0
    rts
docs_key:
// One keyboard scan per physical field gives normal repeat timing even
// when called with IRQs disabled; works on PAL and both NTSC raster sizes.
!:
    bit $d011
    bpl !-
!:
    bit $d011
    bmi !-
    jsr $ff9f
    lda #$ff                    // joystick port 2, only a change counts
    sta $dc00
    lda $dc00
    and #$1f
    cmp docs_joy
    beq docs_getin
    sta docs_joy
    ldx #4
!:  lsr
    bcc docs_stick
    dex
    bpl !-
docs_getin:
    jmp $ffe4
docs_stick:
    lda docs_stick_keys,x
    rts
docs_print:
    stx $fb
    sty $fc
docs_print_pointer:
    ldy #0
!:
    lda ($fb),y
    beq docs_print_done
    jsr $ffd2
    inc $fb
    bne !-
    inc $fc
    jmp !-
docs_print_done:
    rts
docs_page: .byte 0
docs_joy:  .byte $1f
// X after the LSR loop: 0 fire, 1 right, 2 left, 3 down, 4 up
docs_stick_keys: .byte 13, 29, 157, 29, 157
// menu keys, then previous, then next. Fire comes as RETURN.
docs_keys:       .byte 13, 'D', 'M', 3, 95
docs_keys_back:  .byte 157, 145, 'P'
docs_keys_next:  .byte ' ', 29, 17, 'N'
docs_keys_end:
docs_heading: .text "TIE BREAK - PLAYING GUIDE"
              .byte 13, 13, 0
docs_footer: .text "LEFT/RIGHT PAGE  SPACE NEXT  FIRE MENU"
             .byte 13
             .text "RETURN, D OR M: BACK TO THE MENU"
             .byte 13
             .text "PAGE "
             .byte 0
