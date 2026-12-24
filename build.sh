#!/usr/bin/env bash
# build.sh: make the PDF of the Rituale Romanum from latex/.
#
#   ./build.sh            the 6 x 9 inch book   -> build/rituale-6x9.pdf
#   ./build.sh pocket     the 110 x 180 mm book -> build/rituale.pdf
#   ./build.sh all        both
#   ./build.sh clean      remove build/
#
# Options:  --docker      use the TeX Live container instead of a local TeX
#           --runs N      number of LuaLaTeX runs (default 3; references and
#                         line breaks in the chant need all three)
#
# Needs TeX Live 2025 or later, full scheme (LuaLaTeX, gregorio, Alegreya,
# EB Garamond, ygoth), and the font Symbola (Debian/Ubuntu: fonts-symbola).
# With --docker: Docker, and Symbola on this machine.
# Nothing is written outside build/.
set -euo pipefail
cd "$(dirname "$0")"

IMAGE=${RITUALE_IMAGE:-ghcr.io/xu-cheng/texlive-debian:20261001}
runs=3 docker= jobs=()
die() { echo "build.sh: $*" >&2; exit 1; }

while [ $# -gt 0 ]; do
  case $1 in
    6x9)      jobs+=(rituale-6x9) ;;
    pocket)   jobs+=(rituale) ;;
    all)      jobs=(rituale-6x9 rituale) ;;
    clean)    rm -rf build; exit ;;
    --docker) docker=1 ;;
    --runs)   shift; runs=${1:-}; [[ $runs =~ ^[1-9]$ ]] || die "--runs needs a number from 1 to 9" ;;
    -h|--help) sed -n '2,/^set /{/^set /d;s/^# \{0,1\}//;p;}' "$0"; exit ;;
    *)        die "unknown argument: $1 (see --help)" ;;
  esac
  shift
done
[ ${#jobs[@]} -gt 0 ] || jobs=(rituale-6x9)

if [ -n "$docker" ]; then
  docker info >/dev/null 2>&1 || die "Docker is not running"
  symbola=$(fc-list 2>/dev/null | grep -i 'symbola' | head -1 | cut -d: -f1 || true)
  symbola=${SYMBOLA:-$symbola}
  [ -f "$symbola" ] || die "Symbola not found; install it (fonts-symbola) or set SYMBOLA=/path/to/Symbola.ttf"
  mkdir -p build
  args=(--runs "$runs")
  for j in "${jobs[@]}"; do [ "$j" = rituale ] && args+=(pocket) || args+=(6x9); done
  exec docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp \
    -v "$PWD:/book" -v "$(realpath "$symbola"):/usr/share/fonts/symbola/$(basename "$symbola"):ro" \
    -w /book "$IMAGE" ./build.sh "${args[@]}"
fi

for c in lualatex gregorio kpsewhich luaotfload-tool; do
  command -v $c >/dev/null || die "$c not found; install TeX Live (full), or use --docker"
done
for f in Alegreya-Regular.otf EBGaramond-Regular.otf ygoth.otf gregoriotex.sty; do
  kpsewhich $f >/dev/null || die "$f not found in this TeX Live"
done

mkdir -p build
export TEXMFVAR=${TEXMFVAR:-$PWD/build/texmf-var}   # font cache
echo "looking for Symbola (the first time, the font index is made: a minute or two)"
found=$(luaotfload-tool --find=Symbola 2>&1 || true)
if [[ $found == *'Cannot find'* ]]; then
  luaotfload-tool --update >/dev/null 2>&1 || true
  found=$(luaotfload-tool --find=Symbola 2>&1 || true)
  [[ $found != *'Cannot find'* ]] || die "font Symbola not found; install it (Debian/Ubuntu: fonts-symbola)"
fi

cp -R latex/. build/
cd build

# the chant: only the scores that have changed
n=0
for g in chant/*.gabc; do
  t=${g%.gabc}.gtex
  if [ ! -s "$t" ] || ! cmp -s "$g" "$t.src"; then
    gregorio -o "$t" "$g" || die "gregorio failed on $g"
    cp "$g" "$t.src"; n=$((n + 1))
  fi
done
echo "chant: $n scores compiled"

make_book() {
  local j=$1 i
  for i in $(seq "$runs"); do
    echo "$j: run $i of $runs"
    if ! lualatex -interaction=nonstopmode -halt-on-error "$j.tex" > "$j.run$i.txt" 2>&1; then
      grep -A8 '^!' "$j.run$i.txt" >&2 || tail -20 "$j.run$i.txt" >&2
      rm -f "$j.aux" "$j.gaux" "$j.toc" "$j.out"    # may be cut short
      echo "build.sh: $j failed; see build/$j.run$i.txt" >&2; return 1
    fi
  done
  if grep -q 'undefined references\|Rerun to get\|may have changed' "$j.run$runs.txt"; then
    echo "$j: references not settled; run again with more --runs" >&2
  fi
  echo "build/$j.pdf: $(sed -n 's/^Output written on .*(\([0-9]* pages\).*/\1/p' "$j.run$runs.txt")"
}
pids=(); for j in "${jobs[@]}"; do make_book "$j" & pids+=($!); done
ok=0; for p in "${pids[@]}"; do wait "$p" || ok=1; done
exit $ok
