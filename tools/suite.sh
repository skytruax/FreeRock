#!/usr/bin/env bash
# The whole suite of the Python tests, in three parts, for the checkout this script is in.
#
#   tools/suite.sh [a folder for its logs]          by default a new temporary folder, which it names as it begins
#
# (2026-12-04, the audit: the recipe was not in the repository. The suite was run before every merge by scripts kept outside git on
# the music machine, one copied for each branch, so a clone could not run it the way it is run. This is that recipe.)
#
#   Part A   everything but the page and engine tests. One test that is timed by the wall clock is left out
#            (test_a_search_band_from_a_4k_screen_is_read_quickly): beside other work on the machine it is late. Run it by itself.
#   Part B   the page and server tests. They keep real time, and a judge at work beside them makes them late: on the music machine
#            FreeRock's own readers and page writers are frozen while they run (FREEROCK_SUITE_FREEZE) and thawed after.
#   Part C   the player's engine in headless Chrome, given an hour and a half where the machine is busy (FREEROCK_ENGINE_TEST_S).
#
#   FREEROCK_SUITE_CPUS=12-13    the processors the tests are held to (taskset -c). Not set: none.
#   FREEROCK_SUITE_FREEZE=1      for part B, freeze the memory groups `systemctl --user` has for FreeRock's readers and page
#                                writers (FREEZE, below), those not frozen already, and thaw them after. Not set, or no such
#                                groups here: nothing is frozen. The server, a lane and a render are never frozen.
#   FREEROCK_SUITE_PARTS=B       only these parts (letters of ABC). The last line then says which were not run.
#
# The tests run with `--with numba`: without it House's 89 tests are skipped, and only a count says so. The environment is the one
# `uv sync` made in app/ (`--no-sync`: the suite changes nothing in it).
#
# Each part's output is in a.txt, b.txt and c.txt of the folder, and what is said here in its log.txt. The last line is
#     THE SUITE PASSES                               and the status is 0, or
#     THE SUITE DID NOT PASS (A x, B y, C z)         and the status is 1: each part's status from pytest, or "not run".
# Where only some parts were asked for and they passed, the last line says so, and that it is not the whole suite (status 0).
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)" || exit 2
PARTS="${FREEROCK_SUITE_PARTS:-ABC}"
case "$PARTS" in ""|*[!ABC]*) echo "FREEROCK_SUITE_PARTS is letters of ABC, not '$PARTS'" >&2; exit 2 ;; esac
command -v uv > /dev/null || { echo "uv is not on this machine's path: the tests run through it (README.md, Developing)" >&2; exit 2; }
PIN=()
if [ -n "${FREEROCK_SUITE_CPUS:-}" ]; then
    command -v taskset > /dev/null || { echo "FREEROCK_SUITE_CPUS is set and there is no taskset here" >&2; exit 2; }
    PIN=(taskset -c "$FREEROCK_SUITE_CPUS")
fi
OUT="${1:-}"
if [ -z "$OUT" ]; then OUT="$(mktemp -d "${TMPDIR:-/tmp}/freerock-suite.XXXXXX")" || exit 2; fi
mkdir -p "$OUT" && OUT="$(cd "$OUT" && pwd)" || exit 2
cd "$HERE/app" || exit 2
# (How long the engine's test waits for the page to finish: its own default is 400 seconds, too few beside a render.)
export FREEROCK_ENGINE_TEST_S="${FREEROCK_ENGINE_TEST_S:-5400}"
# The groups frozen for part B, as the music machine names them (systemd scopes of the user, freerock-<name>-<a number>.scope):
# the judges' readings and the page writers. Nothing else is in this list, and nothing else is ever frozen.
FREEZE='^freerock-(pages|gate|studyplain|plaincheck|revise-read|liked-read|read-before)-[0-9]+\.scope$'

say() { echo "$(date '+%F %T') $*" | tee -a "$OUT/log.txt"; }
want() { case "$PARTS" in *"$1"*) return 0 ;; esac; return 1; }
run() { ${PIN[@]+"${PIN[@]}"} nice -n 10 uv run --no-sync --with numba python -m pytest -q -p no:cacheprovider "$@"; }
frozen=""
thaw() {
    local sc
    for sc in $frozen; do
        systemctl --user thaw "$sc" || say "COULD NOT THAW $sc: thaw it by hand (systemctl --user thaw $sc)"
    done
    frozen=""
}

say "begun in $HERE on $(git -C "$HERE" rev-parse --short HEAD 2> /dev/null || echo "no commit") ($(git -C "$HERE" log -1 --format=%s 2> /dev/null | cut -c1-60)): parts $PARTS, processors ${FREEROCK_SUITE_CPUS:-not held}, logs in $OUT"
a="not run"; b="not run"; c="not run"
if want A; then
    run --ignore tests/test_forever_engine.py --ignore tests/test_player_page.py --ignore tests/test_server.py --ignore tests/test_pieces_page.py \
        --ignore tests/test_catalog_page.py \
        --deselect tests/test_beacon_image.py::test_a_search_band_from_a_4k_screen_is_read_quickly > "$OUT/a.txt" 2>&1
    a=$?; say "part A (exit $a): $(tail -n 1 "$OUT/a.txt")"
fi
if want B; then
    if [ "${FREEROCK_SUITE_FREEZE:-}" = 1 ]; then
        if command -v systemctl > /dev/null && scopes="$(systemctl --user list-units --type=scope --no-legend 2>&1)"; then
            for sc in $(echo "$scopes" | awk '{print $1}' | grep -E "$FREEZE"); do
                [ "$(systemctl --user show "$sc" -p FreezerState --value)" = frozen ] || frozen="$frozen $sc"
            done
            trap thaw EXIT; trap 'exit 130' INT TERM HUP        # (whatever ends this script, what it froze is thawed)
            for sc in $frozen; do systemctl --user freeze "$sc" || say "could not freeze $sc"; done
            say "frozen for the page and real-time tests:${frozen:- nothing}"
        else
            say "FREEROCK_SUITE_FREEZE is set and systemctl --user has no groups here: nothing is frozen"
        fi
    fi
    run tests/test_pieces_page.py tests/test_player_page.py tests/test_server.py tests/test_catalog_page.py > "$OUT/b.txt" 2>&1
    b=$?
    if [ -n "$frozen" ]; then thaw; say "thawed"; fi
    trap - EXIT INT TERM HUP
    say "part B (exit $b): $(tail -n 1 "$OUT/b.txt")"
fi
if want C; then
    run tests/test_forever_engine.py > "$OUT/c.txt" 2>&1
    c=$?; say "part C, the engine (exit $c): $(tail -n 1 "$OUT/c.txt")"
fi

last() { echo "$*" | tee -a "$OUT/log.txt"; }
if [ "$a" = 0 ] && [ "$b" = 0 ] && [ "$c" = 0 ]; then last "THE SUITE PASSES"; exit 0; fi
for status in "$a" "$b" "$c"; do
    case "$status" in 0|"not run") ;; *) last "THE SUITE DID NOT PASS (A $a, B $b, C $c)"; exit 1 ;; esac
done
last "OF THE THREE PARTS ONLY $PARTS WAS RUN, AND PASSED (A $a, B $b, C $c): THIS IS NOT THE WHOLE SUITE"; exit 0
