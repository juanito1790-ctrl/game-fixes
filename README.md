# game-fixes

These are issues I've run into with games I love playing. You will have to download the original patches, as I have not used assets from other authors. Good luck and have fun! And remember to support the original mod authors and game developers.

Every fix below was tested on my own setup (ROG Ally / Windows). If something doesn't match your setup, open an issue.

---

## Retro games

### The 7th Saga — "The New Class" hack crashes at name entry
**Symptom:** The game crashes at the name-entry screen, or character stats show impossible values in the 800s.

**Cause:** The patch was applied to a *headered* ROM (an extra 512-byte copier header at the start of the file). Every offset in the patch lands 512 bytes off.

**Fix:** Apply the patch to an **unheadered** ROM. If your ROM's file size is 512 bytes over a round number, it has a header. Remove it with a header tool, then patch again.

### Devil May Cry 3 (HD Collection, PC) — cutscene audio drifts out of sync
**Symptom:** Audio starts in sync but falls further behind the longer a cutscene runs.

**Cause:** DMC3's animation speed is tied to framerate. Any dip below 60 fps slows the video while the audio keeps going, and the error adds up.

**Fix (try in order):**
1. Lock the game to a steady 60 fps (RTSS or your GPU driver). It must not fluctuate.
2. Turn VSync on for the game executable.
3. Turn off variable refresh rate / FreeSync for this game.
4. If it still drifts, use DXVK. The HD Collection uses D3D9, so drop DXVK's `d3d9.dll` into the game folder. A packaged version is on Nexus Mods (Devil May Cry HD Collection, mod 242).

---

## Morrowind (OpenMW)

### Combat Redefined — weapons make no sound
The mod ships its weapon sounds in `Sound\CRD\`, but its records point to `Sound\Fx\GV\`. Copy the `.wav` files from `Sound\CRD\` into `Sound\Fx\GV\`.

### Armor is invisible on female characters
`Better Morrowind Armor DeFemm(r).ESP` (and the other DeFemm variants I checked) removes the female body-part entries from dozens of cuirasses, so on a female character the armor renders as nothing. Disable the DeFemm patch.

### Bright magenta mushrooms (Bitter Coast)
Magenta means a missing texture. Your mushroom meshes expect glow maps from **Glowing Bitter Coast**. Install it.

### Bright magenta elf ears
Same problem: the head meshes expect textures from **Westly's Faces Refurbished**. Install it.

### General OpenMW tip
The OpenMW Launcher rewrites `openmw.cfg` when it closes. If you hand-edit your load order, launch with `openmw.exe` directly, or your edits can be overwritten.

---

## Skyrim Special Edition

### After removing or swapping animation mods, equip animations go silent
Rerun **Pandora** (or your behavior generator) after any animation change. A stale behavior cache keeps pointing at files that are gone.

### College of Winterhold — magelight wells show a grate/manhole pattern
With an overhaul like Immersive College of Winterhold plus Base Object Swapper rules, the `MGMagicFirePillar01` effect can end up showing `Clutter_manhole_01.dds` (in `Textures\Winterhold\`). Check your BOS swap rules for that object.

---

## Coming soon
- **Custom Robo V2 (N64):** fixes for the Star Trinket beta (wrong save type causing blank save slots and a black screen, plus crash fixes and the text the beta left in Japanese). The patch will apply **on top of** the original Star Trinket beta, which you get from its original source.
- **Summon Night X: Tears Crown (DS):** why the Englishsubs4all v0.951 patch fails on clean ROM dumps, with a small prep fix. The translation patch itself comes from the translator's GBAtemp thread.

## Credits
- Custom Robo V2 translation: **Star Trinket Translations** (disbanded). History: [r/customrobo post](https://www.reddit.com/r/customrobo/s/zh6eafjUdM)
- Summon Night X: Tears Crown translation: **Englishsubs4all** ([GBAtemp thread](https://gbatemp.net/threads/summon-night-x-tears-crown-translation.484998/))
- All the mod authors whose work these fixes support.
