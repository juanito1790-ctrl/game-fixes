#!/bin/bash
S=/tmp/claude-0/-home-claude/eaf0485a-d197-5aba-847e-661eab78a03b/scratchpad
export DISPLAY=:99
case $1 in
start) pkill -x mupen64plus; sleep 1; pgrep Xvfb >/dev/null || (Xvfb :99 -screen 0 800x600x24 &>/dev/null &); sleep 1
  (/usr/games/mupen64plus --configdir $S/emu --datadir /usr/share/games/mupen64plus --gfx mupen64plus-video-rice --audio dummy --rsp mupen64plus-rsp-hle --windowed --resolution 640x480 "$2" > $S/emu/log.txt 2>&1 &)
  sleep 5; W=$(xdotool search --name "Mupen64Plus" | head -1); xdotool windowfocus --sync $W 2>/dev/null; echo win $W;;
key) W=$(xdotool search --name "Mupen64Plus" | head -1); xdotool windowfocus --sync $W 2>/dev/null; n=${4:-1}; for i in $(seq $n); do xdotool keydown $2; sleep $(echo "${3:-120}/1000"|bc -l); xdotool keyup $2; sleep 0.25; done;;
shot) W=$(xdotool search --name "Mupen64Plus" | head -1); import -window $W $S/emu/$2.png; echo $S/emu/$2.png;;
stop) pkill -x mupen64plus;;
esac
