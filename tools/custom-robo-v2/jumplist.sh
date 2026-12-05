#!/bin/bash
# usage: jumplist.sh rom tag
S=/tmp/claude-0/-home-claude/eaf0485a-d197-5aba-847e-661eab78a03b/scratchpad; E=$S/tools/emu.sh
M=$(python3 -c "import hashlib;print(hashlib.md5(open('$1','rb').read()).hexdigest()[:8].upper())")
head -c 2048 ${SAVE:-/mnt/user-data/attachments/eaf0485a-d197-5aba-847e-661eab78a03b/8692e070-EEP_NCZJ} > ~/.local/share/mupen64plus/save/CUSTOMROBOV2-$M.eep
$E stop; $E start $1 >/dev/null; sleep 18; $E key Return; sleep 3; $E key Return; sleep 4; $E key Shift_L; sleep 4; $E key Shift_L; sleep 4; $E key Shift_L; sleep 4; $E key Down; $E key Shift_L; sleep 14; $E key Return; sleep 3; for i in 1 2 3 4 5 6; do $E key Down; done; $E key Shift_L; sleep 2
$E key Down 100 3; $E shot ${2}_a >/dev/null
