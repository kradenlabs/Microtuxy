#!/bin/bash
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
export PATH="$HOME/.cargo/bin:$PATH"
mkdir -p "$src/apps"
if [ "$#" -ne 1 ]; then echo 'Usage: bash mtc.sh FILE.rs|FILE.py|FILE.micro.py' >&2; exit 2; fi
name=$(basename "$1")
python3 "$src/mtc.py" build "$1" "$src/apps/$name.mtx"
bash "$src/package.sh"
python3 "$src/flash.py" check
echo "After the next RAM boot, run mtc run /apps/$name.mtx"
