# game-fixes

These are issues I've run into with games I love playing. You will have to download the original patches, as I have not used assets from other authors. Good luck and have fun! And remember to support the original mod authors and game developers.

Every fix below was tested on my own setup (ROG Ally / Windows). If something doesn't match your setup, open an issue.

---

## Retro games

### Custom Robo V2 (N64) — Star Trinket beta fixes ✅ fully tested
**Search terms:** Custom Robo V2 English patch blank save slots, white save file, black screen after main menu, freezes, Project64 save type, Star Trinket beta not working.

Blank save slots, black screens, Grand Battle crashes and leftover Japanese text. The patch applies on top of Star Trinket's beta and contains none of their work. See [custom-robo-v2/](custom-robo-v2/README.md).

### Summon Night X: Tears Crown (DS) — v0.951 patch fails on clean dumps
**Status:** the prep fix is verified. The optional follow-up fixes are **work in progress and still being tested.**

**Error messages:** `xdelta3: target window checksum mismatch: XD3_INVALID_INPUT`, Delta Patcher "checksum mismatch", patched ROM won't boot / white screen.

The English patch expects a ROM with its DSi signature block zeroed. A tiny prep patch fixes that; the translation itself comes from Englishsubs4all. See [summon-night-x/](summon-night-x/README.md).

### The 7th Saga — "The New Class" hack crashes at name entry
**Symptom:** The game crashes at the name-entry screen, or character stats show impossible values in the 800s. (Search terms: 7th Saga New Class crash, freeze at name entry, stats 800, headered vs unheadered.)

**Cause:** The patch was applied to a *headered* ROM (an extra 512-byte copier header at the start of the file). Every offset in the patch lands 512 bytes off.

**Fix:** Apply the patch to an **unheadered** ROM. If your ROM's file size is 512 bytes over a round number, it has a header. Remove it with a header tool, then patch again.

### Devil May Cry 3 (HD Collection, PC) — cutscene audio drifts out of sync
**Symptom:** Audio starts in sync but falls further behind the longer a cutscene runs. (Search terms: DMC3 HD cutscene audio desync, voices out of sync, lip sync drift, ROG Ally / Steam Deck.)

**Cause:** DMC3's animation speed is tied to framerate. Any dip below 60 fps slows the video while the audio keeps going, and the error adds up.

**Fix (try in order):**
1. Lock the game to a steady 60 fps (RTSS or your GPU driver). It must not fluctuate.
2. Turn VSync on for the game executable.
3. Turn off variable refresh rate / FreeSync for this game.
4. If it still drifts, use DXVK. The HD Collection uses D3D9, so drop DXVK's `d3d9.dll` into the game folder. A packaged version is on Nexus Mods (Devil May Cry HD Collection, mod 242).

---

## Morrowind (OpenMW)

### Combat Redefined — weapons make no sound
*(Search terms: OpenMW Combat Redefined no weapon sounds, silent swings, missing sound Fx\GV.)*

The mod ships its weapon sounds in `Sound\CRD\`, but its records point to `Sound\Fx\GV\`. Copy the `.wav` files from `Sound\CRD\` into `Sound\Fx\GV\`.

### Armor is invisible on female characters
*(Search terms: OpenMW invisible cuirass female, glass armor invisible, Better Morrowind Armor DeFemm.)*

`Better Morrowind Armor DeFemm(r).ESP` (and the other DeFemm variants I checked) removes the female body-part entries from dozens of cuirasses, so on a female character the armor renders as nothing. Disable the DeFemm patch.

### Bright magenta mushrooms (Bitter Coast)
*(Search terms: Morrowind pink/purple mushrooms, magenta texture, missing texture Bitter Coast.)*

Magenta means a missing texture. Your mushroom meshes expect glow maps from **Glowing Bitter Coast**. Install it.

### Bright magenta elf ears
*(Search terms: OpenMW pink elf ears, magenta ears, purple head texture.)*

Same problem: the head meshes expect textures from **Westly's Faces Refurbished**. Install it.

### General OpenMW tip
The OpenMW Launcher rewrites `openmw.cfg` when it closes. If you hand-edit your load order, launch with `openmw.exe` directly, or your edits can be overwritten.

---

## Skyrim Special Edition

### After removing or swapping animation mods, equip animations go silent
*(Search terms: Skyrim equip animation not playing, draw/sheathe animation missing after uninstall, Pandora behavior cache.)*

Rerun **Pandora** (or your behavior generator) after any animation change. A stale behavior cache keeps pointing at files that are gone.

### College of Winterhold — magelight wells show a grate/manhole pattern
*(Search terms: Skyrim College of Winterhold bridge texture wrong, MGMagicFirePillar01, manhole texture, ICOW Base Object Swapper.)*

With an overhaul like Immersive College of Winterhold plus Base Object Swapper rules, the `MGMagicFirePillar01` effect can end up showing `Clutter_manhole_01.dds` (in `Textures\Winterhold\`). Check your BOS swap rules for that object.

---

## Tools
The scripts behind these patches are in [tools/](tools/README.md), for anyone who wants to dig in.

## Credits
- Custom Robo V2 translation: **Star Trinket Translations** (disbanded). History: [r/customrobo post](https://www.reddit.com/r/customrobo/s/zh6eafjUdM)
- Summon Night X: Tears Crown translation: **Englishsubs4all** ([GBAtemp thread](https://gbatemp.net/threads/summon-night-x-tears-crown-translation.484998/))
- All the mod authors whose work these fixes support.
