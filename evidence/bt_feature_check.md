# Frozen feature check for `bt`

We used commit `6e6d584` to re-extract features on Voyager from the frozen index, labels, and decompiler artifacts. We aligned both tables by record, split, body hash, optimization level, symbol state, and decompiler. All 69 feature columns matched exactly across 14,731 rows, including `asm_load`, `asm_store`, and their fractions.

The instruction parser found zero `bt` instructions with a memory operand in the 7,924 full-run and 279 `-Os` transfer disassembly files.

The verified Parquet snapshot has SHA-256 `b75e2eee70021cbfb12287d70b6696b474e01d4f2f486affa506455c67b2fc86`. [Feature snapshot](features.parquet)
