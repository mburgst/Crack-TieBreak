; Dali v0.3 memory depacker, adapted for ca65 and documented NMOS 6502 opcodes.
; Adapted from dzx0_dali.asm bundled with Krill v194. Original Dali algorithm
; and assembler implementation by Tobias Bindhammer; changes here are marked
; additions: XY source ABI, two mode entries, header setup and LAX replacement.
; Repeat lengths with zero low byte use Krill's corrected match-page entry.
;
; (c) Copyright 2021 by Tobias Bindhammer. All rights reserved.
;
; Redistribution and use in source and binary forms, with or without
; modification, are permitted provided that the following conditions are met:
; * Redistributions of source code must retain the above copyright notice,
;   this list of conditions and the following disclaimer.
; * Redistributions in binary form must reproduce the above copyright notice,
;   this list of conditions and the following disclaimer in the documentation
;   and/or other materials provided with the distribution.
; * The name of its author may not be used to endorse or promote products
;   derived from this software without specific prior written permission.
;
; THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
; AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
; IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
; ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER BE LIABLE FOR ANY
; DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES
; (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES;
; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND
; ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
; (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
; SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
;
; ABI:
;   X/Y = low/high pointer to BE16 destination header (skip the PRG's LE16
;         packed-load header before copying a file to memory).
;   JSR dali_memory_unpack         : --no-inplace stream, explicit EOF.
;   JSR dali_memory_unpack_inplace : default in-place stream, loaded at its
;                                   original PRG packed-load address.
;   Clobbers A/X/Y/P, ZP $f0-$f5, own self-modifying code; allow 8 stack bytes
;   including the caller's JSR return address.
;   Interrupts must remain disabled; expose RAM under ROM/I/O as necessary.
;   Output/source/code must obey the overlap layout described above. The
;   in-place entry MUST NOT receive arbitrarily relocated packed data.

dali_bits   = $f0
dali_dst    = $f1
dali_src    = $f3
dali_len_hi = $f5

dali_memory_unpack:
    lda #0
    beq dali_memory_setup
dali_memory_unpack_inplace:
    lda #1
dali_memory_setup:
    sta dali_inplace_flag
    stx dali_src
    sty dali_src+1
    ldx #2
    stx dali_bits
    ldy #0
dali_header_loop:
    lda (dali_src),y
    sta dali_dst-1,x
    inc dali_src
    bne :+
    inc dali_src+1
:
    dex
    bne dali_header_loop
    sty dali_offset_lo+1
    sty dali_offset_hi+1
    sty dali_len_hi
    beq dali_start_over

dali_end_check:
    lda dali_inplace_flag
    beq dali_start_over
    lda dali_dst
    cmp dali_src
    bne dali_start_over
    lda dali_dst+1
    cmp dali_src+1
    bne dali_start_over
    rts

dali_start_over:
    lda #1
    lsr dali_bits
    bcs dali_match
dali_literal:
    lsr dali_bits
    bcs dali_literal_ready
dali_literal_elias:
    lsr dali_bits
    rol a
    lsr dali_bits
    bcc dali_literal_elias
dali_literal_ready:
    bne :+
    jsr dali_refill_bits
:
    tax
dali_literal_page:
dali_copy_literal:
    lda (dali_src),y
    sta (dali_dst),y
    inc dali_src
    beq dali_inc_src3
dali_inc_src3_back:
    inc dali_dst
    beq dali_dst_inc
dali_dst_inc_back:
    dex
    bne dali_copy_literal
    lda dali_len_hi
    bne dali_literal_more
    rol a
    lsr dali_bits
    bcs dali_match

dali_repeat:
    lsr dali_bits
    bcs dali_repeat_ready
dali_repeat_elias:
    lsr dali_bits
    rol a
    lsr dali_bits
    bcc dali_repeat_elias
dali_repeat_ready:
    bne :+
    jsr dali_refill_bits
    beq dali_match_page
:
    sbc #1
dali_match_big:
    eor #$ff
    tay
dali_match_page:
    eor #$ff
dali_match_len2:
    adc dali_dst
    sta dali_dst
    bcs dali_clear_carry
    dec dali_dst+1
dali_clear_carry_back:
dali_offset_lo:
    sbc #0
    sta dali_match_source
    lda dali_dst+1
    tax                         ; replaces the original undocumented LAX.
dali_offset_hi:
    sbc #0
    sta dali_match_source+1
dali_copy_match:
dali_match_source = *+1
    lda $beef,y
    sta (dali_dst),y
    iny
    bne dali_copy_match
    inx
    stx dali_dst+1
    lda dali_len_hi
    beq dali_end_check
dali_match_more:
dali_literal_more:
    dec dali_len_hi
    txa
    beq dali_literal_page
    tya
    bcs dali_match_page

dali_dst_inc:
    inc dali_dst+1
    bcs dali_dst_inc_back
dali_inc_src3:
    inc dali_src+1
    bcs dali_inc_src3_back

dali_match_elias:
    lsr dali_bits
    rol a
dali_match:
    lsr dali_bits
    bcc dali_match_elias
    bne :+
    jsr dali_refill_bits
    beq dali_length_done
:
    sbc #1
    lsr a
    sta dali_offset_hi+1
    lda (dali_src),y
    ror a
    sta dali_offset_lo+1
    inc dali_src
    beq dali_inc_src1
dali_inc_src1_back:
    lda #1
    ldy #$fe
    bcs dali_match_len2
dali_new_length_elias:
    lsr dali_bits
    rol a
    lsr dali_bits
    bcc dali_new_length_elias
    bne dali_match_big
    ldy #0
    jsr dali_refill_bits
    bne dali_match_big
    inc dali_len_hi
    bcs dali_match_big

dali_clear_carry:
    clc
    bcc dali_clear_carry_back
dali_inc_src1:
    inc dali_src+1
    bne dali_inc_src1_back
dali_inc_src2:
    inc dali_src+1
    bne dali_inc_src2_back

dali_refill_bits:
    tax
    lda (dali_src),y
    ror a
    sta dali_bits
    inc dali_src
    beq dali_inc_src2
dali_inc_src2_back:
    txa
    bcs dali_length_done
dali_get_loop:
    lsr dali_bits
dali_length16_shift:
    rol a
    bcs dali_length16
    lsr dali_bits
    bcc dali_get_loop
    beq dali_refill_bits
dali_length_done:
    rts
dali_length16:
    pha
    tya
    jsr dali_length16_shift
    sta dali_len_hi
    pla
    bne :+
    dec dali_len_hi
    tya
:
    rts
dali_inplace_flag:
    .byte 0
dali_memory_end:
