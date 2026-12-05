# Custom Robo V2 (N64) — fixes for the Star Trinket beta (v1.50)

> **✅ Fully tested:** played through the story, the ending credits and the Grand Battle post-game, on emulator and Wii VC.

This patch contains **only my fixes**. It does not include Star Trinket's translation.
You apply it **on top of** their beta, which you get from its original source.

## What it fixes
- **Blank save slots / black screen after the main menu.** The beta changed the ROM header,
  so emulators gave the game the wrong save type (4Kbit EEPROM). The header now declares
  16Kbit EEPROM and the header checksum is recalculated.
- **Text freeze** when fast-forwarding through screen-shake lines.
- **Black screen after the ending credits.**
- **Grand Battle:** Battle Rules crash, towers not checking trophy requirements, and buildings
  (like Kengo's fort) failing because of Japanese/English name mismatches.
- **Challenge battles** broken by a mistranslated rental part ("Ray II").
- **Text the beta left in Japanese:** glossary, strategy advice, part descriptions, menus,
  stage names, name entry, file/save messages, and several menu graphics.

## How to apply
1. Start with the Japanese ROM in **.z64 (big-endian)** format.
   MD5 `115118DD5E0F02D82BA1BF070A7B78F1`
2. Apply **Star Trinket's Custom Robo V2 beta patch** (`Custom_Robo_V2_Beta_v1.0.xdelta`) with xdelta.
   The community [Custom Robo V2 English Patch Guide](https://docs.google.com/document/d/1urFfaK3tyU46fJrpiXRZy3mFue0FkPGaY1TB0a6KuHk/edit) links to the beta and explains xdeltaUI step by step.
   Result MD5 `40BACE56FB06114D816680CD7D2EFA7A`
3. Apply `CustomRoboV2_fixes_v1.50_apply-on-beta.bps` to that result with
   [Floating IPS (Flips)](https://github.com/Alcaro/Flips) or any BPS patcher.
   Result MD5 `1C138BD0729C438A139CD7C72B8148E0`

## Wii Virtual Console version
For injecting into a Wii VC WAD (for example with FriishProduce), apply
`CustomRoboV2_fixes_v1.50_WiiVC_apply-on-beta.bps` in step 3 instead.
Result MD5 `F33666C2AFA91FD237BB01993B66B13F`.
It differs from the regular build only in the header ID bytes (0x3C–0x3F): it keeps the original
game ID that Virtual Console expects instead of the save-type tag emulators read.

## Known beta problems this patch fixes
The community guide lists workarounds for the beta. With this patch you don't need them for:
- **White save slots that soft-lock** when started (the wrong save type).
- **Crashing when skipping dialogue in shaking text boxes** (many in Takuma Academy).

## Untested: avoid the lackey in the bed room
Near the end of the main story there's a lone generic lackey in a room full of beds.
The community guide says **talking to him soft-locks the beta**. I haven't tested whether
this patch fixes it, so **don't talk to him** and save before entering that room.
If you test it, please open an issue with the result.

## Notes
- **Project64:** set Save Type to 16-kbit EEPROM in the game's settings. mupen64plus-based
  emulators (RetroArch, simple64, RMG), ares, EverDrive 64 and SummerCart64 detect it automatically.
- Delete any save made with the unfixed beta.
- Still Japanese: text drawn into some graphics (controller diagram, title logo) and debug labels.

## Credits
Translation: **Star Trinket Translations** (disbanded). Their beta is their work, so please get it
from them. Project history: [r/customrobo post](https://www.reddit.com/r/customrobo/s/zh6eafjUdM)
