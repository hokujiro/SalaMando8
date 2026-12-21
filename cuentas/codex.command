#!/bin/sh
cd "$HOME" || exit 1
export PATH="$PATH:$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin"
bundle="/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex"
if [ -x "$bundle" ]; then exec "$bundle" login; fi
exec codex login
