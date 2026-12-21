#!/bin/sh
cd "$(dirname "$0")" || exit 1
export PATH="$PATH:$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin"
if [ ! -x Sala.app/Contents/MacOS/Sala ]; then ./compilar.command || exit 1; fi
exec ./Sala.app/Contents/MacOS/Sala "$@"
