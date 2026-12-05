# Tools

The scripts I used to build the patches in this repo. They're rough, written to get one job done,
and shared as-is in case they save someone else a few late nights.
No ROMs, game files, savestates or other people's translations are included.

| Folder | Game | What's in it |
|---|---|---|
| [custom-robo-v2/](custom-robo-v2/) | Custom Robo V2 (N64) | LZ (de)compressor, script text editor, ROM checksum fixer, Wii save helper, emulator test scripts, and the one-off fix scripts for each patch version (`v142.py`…`v147.py`, `towerfix.py`) |
| [black-matrix/](black-matrix/) | Black/Matrix (Sega Saturn) | Saturn CD image reader/writer, script dumper and rebuilder, text and font helpers, movie extract/insert, and a **Duck TrueMotion 1 encoder** with subtitle burn-in. ⚠️ The script tools need a character table that isn't included. Has its own README. |
| [summon-night-x/](summon-night-x/) | Summon Night X: Tears Crown (DS) | NDS ROM filesystem and Nitro format tools, script dump/find/apply with width checks, graphics editor, font tools, build-and-patch pipeline, emulator automation (needs py-desmume). Has its own README. **Work in progress.** |

### Looking for Black/Matrix in English?
There's a translation in progress at
**[retrogamingreloaded/black-matrix-translation](https://github.com/retrogamingreloaded/black-matrix-translation)**.
Go play it, and if you can spare the time, help them playtest.

The tools in black-matrix/ are here in an attempt to be useful. Somewhere out there is someone who has
always wanted to re-encode Duck TrueMotion 1 video on a 1990s Sega disc. This folder is for you.

## Requirements
Python 3.10+. Some tools also need Pillow, numpy, ndspy, py-desmume or xdelta3, and the TM1 encoder needs a
C compiler. Paths and file names inside the scripts may need editing for your setup.

## Fonts
- `summon-night-x/tools/fonts/Silkscreen*.ttf`: Silkscreen by Jason Kottke, SIL Open Font License (`OFL.txt` included)
