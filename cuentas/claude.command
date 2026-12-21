#!/bin/sh
cd "$HOME" || exit 1
export PATH="$PATH:$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin"
exec claude auth login
