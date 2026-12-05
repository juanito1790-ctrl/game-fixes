# Summon Night X ~Tears Crown~ — English fix toolkit

> **Not included here:** the `rom/` patches and `states/` savestates (they contain other people's
> work and game data) and `tools/maps.png` (game graphics). Before running `setup.py`, put these in `rom/`:
> - `summonx-e-0.951.xdelta`: Englishsubs4all's v0.951, from their [GBAtemp thread](https://gbatemp.net/threads/summon-night-x-tears-crown-translation.484998/)
> - `current-fixed.xdelta`: build it once by applying the prep patch, v0.951 and
>   `SummonNightX_fixes_apply-on-v0.951.bps` (see [summon-night-x/](../../summon-night-x/README.md)),
>   then making an xdelta from the prepped ROM (MD5 `cc22b828…`) to the result.
>
> Make your own savestates with the emulator tools. `maps.txt` still lists the area ids.
> **Status: work in progress.**


Rebuilt December 2026 after the original working folder was lost. Every tool here was
checked against the current release (patched ROM MD5 `26b3e0cea8699d980e2a2a9e81a2285e`):
an unchanged build reproduces it bit-for-bit, and building from 0.951 reproduces every file.

## Setup (once)

```
pip install ndspy py-desmume pillow numpy        (needs Python 3.10+)
xdelta3 on PATH  (Windows: xdelta3.exe from https://github.com/jmacd/xdelta/releases)
python setup.py "C:\...\4370 - Summon Night X - Tears Crown (JP).nds"
```
This recreates `rom/` (JP, 0.951, current release) and `work/` (the fixed files) from the
two patches in `rom/`. ROM files are not included in this folder.

## Everyday workflow

| Job | Command |
|---|---|
| Find a line | `python tools/script.py find "words"` (English or Japanese) |
| Whole script, JP next to EN, overflow flags | `python tools/script.py dump script.tsv` |
| Fix text | write `edits.tsv` (file, block, line, english[, wrap]) then `python tools/script.py apply edits.tsv` |
| Build | `python tools/build.py` → `out/summonx_en_fixed.nds` |
| Build + patch | `python tools/build.py --patch` → `out/summonx-e-0.951-fixed.xdelta` (verified roundtrip) |
| Release | `python tools/build.py --release` (also makes the new ROM the base for the next round) |
| Check text width | `python tools/font.py width "text / second line"` |

Text notation: ` / ` = new line, `{20}` = new page, `{XX}` = other control codes
(portraits etc.). `apply` re-wraps a line only if it overflows; the translator's breaks are
kept otherwise.

Box sizes (measured in-game): dialogue 176 px × 3 lines, 3rd line 168 px (the "next"
arrow covers it); item/skill descriptions 244 px × 2 lines; quest panels (lines with ★)
176 px × 6 lines. The 28 lines the dump still flags are long recap/diary entries that use a
bigger box. They are unchanged from 0.951.

## Testing in the emulator (`tools/emu/`)

Savestates in `states/` (made with the current release):

| State | Where |
|---|---|
| `title_menu.ds` | title screen, NEW GAME button |
| `field.ds` | Celestia Castle terrace after the prologue (free control) |
| `stairs.ds` | 2F hallway on the stairs (GO button at 166,58) — the warp starting point |
| `stlea_town.ds` | Royal Capital St. Lea, after the arrival event |
| `shopdoor.ds` | outside the St. Lea weapon shop (IN button at 143,58) |
| `shop_buy.ds` | weapon shop buy list |
| `battle.ds` | random battle on Greece Plains, command menu |

```
python tools/emu/drive.py ROM STATE OUT_STATE "commands"      script input + screenshots
python tools/emu/warp.py ROM states/stairs.ds OUT.ds 403000110 <area id> "T:166,58"
python tools/emu/vram.py ROM STATE OUTDIR                     background layers + tile usage
python tools/emu/findcause.py STATE "commands"                which changed file breaks a screen
```
`tools/maps.png` shows every area's minimap with its id (for warp). Commands: `A`, `B`,
`DOWN+LEFT:60` (hold 60 frames), `w:120` (wait), `T:x,y` (tap), `mash:600` (press A
repeatedly), `shot:file.png`, `save:file.ds`. Shop scenario example:
`states/shopdoor.ds "T:143,58 w:240 mash:200 shot:shop.png"`.

## Graphics (`tools/nitro.py`, `tools/gfxedit.py`, `tools/draw.py`)

`nitro.py` reads/writes NARC archives, tile sheets, palettes, screen layouts and sprite
cells, and renders them (`nitro.py screens ARCHIVE OUTDIR`). `gfxedit.Editor` edits
screen pixels safely and `draw.py` makes text/erase pixel sets (fonts: the game's own,
Silkscreen, or any TTF). **After any graphics edit run**
`python tools/gfxedit.py verify ORIGINAL.narc EDITED.narc --pair 109:2 110:2 111:2 112:2`
(the pairs are for the field menu file) **and check the screen in the emulator.**

### Rules learned the hard way (the shop stripe bugs)
1. **Screens share tiles.** Editing a shared tile changes every screen using it, so edits go
   on a copy unless every user wants the same change.
2. **Multi-sheet files overlap at runtime.** The field menu file (`SCR_FLD00001`) has
   sheets of 1024, 320 and 192 tiles; in shops the game loads the small sheet over tiles
   0–191 of the big one. So in sheet 0, tiles below 320 are never used for new content or
   merging, and no entry is moved from a high tile to a low one. Breaking this is what
   striped the shop.
3. **The field menu has companion files.** `SCR_FLD00010/20/30` carry copies of the same
   sheets and layouts, and many screens (the shop included) load from those. Change them
   together.
4. **Unreferenced tiles may be drawn by game code.** New tiles only go where duplicates were
   merged away, or (last resort) into blank, never-used tiles above the reserved range.
5. **A layout doesn't say which sheet it uses.** Screens 109–112 (shop name tags) use
   field sheet 2; 15, 16, 86, 88, 89 and 114 use sheet 1. An unknown layout is only merged
   when the tiles match in every sheet.

## Folder layout
```
setup.py              recreate rom/ and work/ from your JP ROM
tools/romfs.py        ROM files: list, extract, diff, layout-preserving build, xdelta
tools/text.py         dtx/dpk text containers + the patch's ASCII encoding (charmap.json)
tools/font.py         the game font: widths, wrapping, rendering
tools/script.py       dump / find / apply script edits
tools/build.py        build ROM and patch
tools/nitro.py        graphics formats
tools/gfxedit.py      safe screen editor + verify
tools/draw.py         text/erase pixel helpers; tools/fonts/ (Silkscreen, OFL licence)
tools/maps.py         area index (maps.png / maps.txt)
tools/emu/            drive, warp, vram, findcause
states/               emulator savestates (DeSmuME 0.9.12 / py-desmume)
rom/                  the two patches (+ ROMs after setup)
work/                 files changed by the fixes (after setup)
```
Not rebuilt: the one-off scripts that redrew the 143 minimap labels and the title/sprite
text. Their results are in the current release (and in `work/`); new graphics edits go
through `gfxedit` + `draw`.
