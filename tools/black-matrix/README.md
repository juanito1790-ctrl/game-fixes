# Black/Matrix (Sega Saturn) tools

General-purpose tools for poking at the Japanese Black/Matrix disc. No game text, translation or game files are included.
For the English translation, go to **[retrogamingreloaded/black-matrix-translation](https://github.com/retrogamingreloaded/black-matrix-translation)**.

> **⚠️ Heads up: the character table isn't included.** `bm_dump.py`, `scenario.py` and the text helpers need a
> `.tbl` file that maps the game's 16-bit glyph codes to characters. You'll have to build it yourself from the font in
> `SYSTEM.DAT` (each glyph's position in the font is its text code). Without it, the script tools won't run.

| File | What it does |
|---|---|
| `cdimage.py` | Read/write files inside a Saturn MODE1/MODE2 .bin track (sector headers and EDC/ECC handled) |
| `bm_dump.py` | Dump every message in `SCENARIO.DAT` to a CSV. Opcode `0x16`/`0x14`/`0x15` messages, `F000` = line break, `F101` = master's name. Needs a character table (`.tbl`) you build from the game font |
| `scenario.py` | Rebuild `SCENARIO.DAT` with new message text and relocate the script's jump addresses |
| `textenc.py` | Text table loading, encoding and word-wrapping helpers |
| `font.py` | Draws a narrow 2-letters-per-tile font for the 16x12 font in `SYSTEM.DAT` (uses `pf_6x12`) |
| `bm_movies.py` | Extract the cutscene AVIs from Track 2, with WAV audio for transcription and MP4 previews |
| `movieinsert.py` | Put re-encoded AVIs back into Track 2 and update Track 1's file table |
| `tm1/tm1beam.c` | **A Duck TrueMotion 1 encoder.** ffmpeg can decode TM1 but not encode it. Build: `gcc -O2 -o tm1beam tm1beam.c -lm` |
| `tm1/tm1dec.py`, `avi.py`, `avirw.py` | TM1 frame decoding and AVI reading/writing |
| `tm1/subburn.py`, `plain.py`, `rewrap.py`, `run_all.py` | Burn .srt subtitles into TM1 movies (`run_all.py` has paths to edit at the top) |

These were written to get one job done. Expect to edit paths.
