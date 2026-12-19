# cc65 Windows toolchain snapshot

Acquired 24 October 2026 through the Windows Snapshot link on the official https://cc65.github.io/ page, which leads to https://sourceforge.net/projects/cc65/files/cc65-snapshot-win32.zip/download . Followed SourceForge's actual download redirect after its HTML landing response.

- Archive: `cc65-snapshot-win32.zip`
- Archive bytes: 29,239,613
- SHA-256: `0C645591BBC5EC1C5D79BFD11723B84B9E24CBA6C831EE0D4C559B106B29C24C`
- ca65/ld65 report `V2.19 - Git 5725066`
- ca65.exe SHA-256: `da72a6309891cd08dfde4e6e9684dc62f3a58d237812393c026c62cb27d984fe`
- ld65.exe SHA-256: `fdc0958724f11f886a3058f3227d21880fe8bb00f27d82007219f4ee1939e17e`

The snapshot is preserved locally so later remote snapshot updates do not silently change this build's toolchain. The preparatory loader build uses only ca65 and ld65 from its extracted `upstream/bin` directory.
