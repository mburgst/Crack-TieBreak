.setcpu "6502"
.segment "CODE"
.export dali_memory_unpack,dali_memory_unpack_inplace,dali_memory_end
.include "src/onefile/dali_memory.inc"
