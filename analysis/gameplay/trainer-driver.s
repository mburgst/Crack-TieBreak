.setcpu "6502"
.segment "CODE"
.export hook_point,hook_set,hook_match,trainer_side,trainer_hooks_end
.include "../../src/release/trainer_hooks.inc"
