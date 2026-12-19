"""Compatibility command for the corrected normal-DOS loader proof.

The former fixture used incompatible Dali 0.3.5 output and left BASIC ROM
mapped over packed bytes. Delegate to the corrected hash-bound native matrix.
"""
from probe_loader import main

if __name__ == '__main__':
    main()
