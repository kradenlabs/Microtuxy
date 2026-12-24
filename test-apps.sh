#!/bin/bash
set -eu
cd "$(dirname "$0")"
log=$(mktemp)
trap 'rm -f "$log"' EXIT
(
 sleep 5
 printf 'python -V\nmicropython -c "print(6*7)"\nmtc run /apps/hello.rs.mtx\nmtc run /apps/hello.py.mtx\nmtc run /apps/blink.micro.py.mtx\n'
 sleep 7
 printf 'mtc build /examples/hello.py /tmp/test.mtx\nmtc run /tmp/test.mtx\nmtc build /examples/blink.micro.py /tmp/mp.mtx\nmtc run /tmp/mp.mtx\nfree\n'
 sleep 28
 printf '\001x'
) | timeout 55 bash emu.sh >"$log" 2>&1
sed -n '/^Microtuxy |/,$p' "$log"
grep -q '^Hello from Rust' "$log"
test "$(grep -c '^Hello from Python on Microtuxy! 65534' "$log")" = 2
test "$(grep -c '^MicroPython tick 3' "$log")" = 2
