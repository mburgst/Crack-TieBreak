.encoding "petscii_upper"
// Resident startup reader for our newly written game guide.
// Import docs_pages.asm separately. This source has no fixed origin.
// Entry: docs_reader. Returns A=1 to play, A=0 for startup menu.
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
    cmp #13
    beq docs_play
    cmp #'M'
    beq docs_menu
    cmp #'P'
    beq docs_previous
    cmp #157
    beq docs_previous
    cmp #'N'
    beq docs_next
    cmp #' '
    beq docs_next
    cmp #29
    beq docs_next
    jmp docs_poll
docs_previous:
    lda docs_page
    beq docs_poll
    dec docs_page
    jmp docs_redraw
docs_next:
    lda docs_page
    cmp #DOCS_PAGE_COUNT-1
    bcs docs_poll
    inc docs_page
    jmp docs_redraw
docs_play:
    lda #1
    rts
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
    jmp $ffe4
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
docs_heading: .text "TIE BREAK - PLAYING GUIDE"
              .byte 13, 13, 0
docs_footer: .text "N/SPACE NEXT   P BACK   M MENU"
             .byte 13
             .text "RETURN: PLAY WITHOUT RELOADING"
             .byte 13
             .text "PAGE "
             .byte 0
