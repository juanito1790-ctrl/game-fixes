# Summon Night X: Tears Crown (DS) — why the v0.951 English patch fails, and a prep fix

This folder contains none of Englishsubs4all's work. The translation is by **Englishsubs4all**.
Get their patch from the [GBAtemp thread](https://gbatemp.net/threads/summon-night-x-tears-crown-translation.484998/).

## The problem
The v0.951 patch was made from a copy of the ROM with 3.5 KB of signature data
(the DSi whitelist and RSA block at 0x200–0xFFF) zeroed out. A clean, complete dump still has that data, so:
- xdelta / Delta Patcher refuses the patch with a checksum error, or
- with checksums turned off, you get a broken ROM.

## The fix
1. Start with the clean Japanese ROM. MD5 `7479ADEFDF60A9210D57B57C84C99F91`
2. Apply `SummonNightX_prep_for_v0.951.bps` with [Floating IPS (Flips)](https://github.com/Alcaro/Flips)
   or any BPS patcher. This only zeroes 0x200–0xFFF.
   Result MD5 `CC22B8284496B0233044D075A68BBAE6`
   (No patcher? Zero bytes 0x200–0xFFF in a hex editor. It's the same thing.)
3. Apply Englishsubs4all's v0.951 xdelta patch to that file as normal.
   Result MD5 `9F029BDD8156081DC36E2BEB12FD865C`, CRC32 `43F97788`

## Optional: extra fixes on top of v0.951
> **⚠️ Work in progress.** These follow-up fixes are still being tested. Expect bugs, and keep a backup of your saves.

`SummonNightX_fixes_apply-on-v0.951.bps` is my own follow-up work, applied **after** step 3.
It contains only the changes I made, not the v0.951 translation.

4. Apply `SummonNightX_fixes_apply-on-v0.951.bps` to the v0.951 ROM (MD5 `9F029BDD8156081DC36E2BEB12FD865C`).
   Result MD5 `26B3E0CEA8699D980E2A2A9E81A2285E`

What it changes:
- Title screen logo and about 20 other screen graphics (menus, shop, options, battle, map, memories)
- Voice Theater and ending text
- Text corrections across items, skills, summons, characters, shops, saves, story events and bond (confidence) scenes
- Supporting code changes in three overlays

## Notes
- This is a beta translation (99% of text). Any bugs in the translation itself are still there.
- The finished ROM has no DSi signature block. That doesn't matter on emulators or flashcarts:
  it plays fine from an **R4 flashcart on a DSi** (that's how I play it). To launch it from the DSi/3DS menu without a flashcart, use TWiLight Menu++ or nds-bootstrap.
