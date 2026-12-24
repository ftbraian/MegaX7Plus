#!/bin/bash
# Prepara .ferramentas/ (mtools, mkfs.fat, Python 3.12) e .venv/, sem senha e sem Homebrew.
# Uso: make ferramentas. Para desfazer: apague .ferramentas e .venv.
set -euo pipefail
R="$(cd "$(dirname "$0")/.." && pwd)"; F="$R/.ferramentas"; mkdir -p "$F/bin"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT

baixar() {  # url sha256 pasta
  mkdir -p "$T/$3"; curl -fsSL --retry 3 -o "$T/$3.tgz" "$1"
  echo "$2  $T/$3.tgz" | shasum -a 256 -c - >/dev/null || { echo "soma errada: $1"; return 1; }
  tar xzf "$T/$3.tgz" -C "$T/$3" --strip-components 1
}
mtools() {
  baixar https://ftp.gnu.org/gnu/mtools/mtools-4.0.49.tar.gz 10cd1111da87bf2400a380c1639a6cba8bfb937a24f9c51f5f88d393ae5f6f76 mtools
  cd "$T/mtools"; ./configure --prefix="$F"; make -j4 mtools
  cp mtools "$F/bin/"; for n in mmd mcopy mdel mdir; do ln -sf mtools "$F/bin/$n"; done
}
dosfs() {
  baixar https://github.com/dosfstools/dosfstools/releases/download/v4.2/dosfstools-4.2.tar.gz 64926eebf90092dca21b14259a5301b7b98e7b1943e8a201c7d726084809b527 dosfs
  cd "$T/dosfs"
  # sys/sysmacros.h so existe no Linux; no macOS major/minor vem de sys/types.h
  if [ "$(uname)" = Darwin ]; then grep -rl 'sys/sysmacros.h' src --include='*.[ch]' | while read -r a; do sed -i '' '/sys\/sysmacros.h/d' "$a"; done; fi
  ./configure --prefix="$F"; make -j4 -C src mkfs.fat; cp src/mkfs.fat "$F/bin/"
}
python() {
  python3 -m venv "$T/uv"; "$T/uv/bin/pip" -q install uv
  export UV_PYTHON_INSTALL_DIR="$F/python" UV_CACHE_DIR="$T/cache"
  [ -x "$R/.venv/bin/python" ] || "$T/uv/bin/uv" venv --python 3.12 --managed-python "$R/.venv"
  "$T/uv/bin/uv" pip install --python "$R/.venv/bin/python" -r "$R/requirements.txt"
}
# cada parte em seu processo; "set -e" vale dentro de cada um
ruim=0; nomes=(mtools dosfs python); pids=()
for n in "${nomes[@]}"; do ( set -e; "$n" ) >"$F/$n.log" 2>&1 & pids+=($!); done
for i in 0 1 2; do
  if wait "${pids[$i]}"; then echo "ok    ${nomes[$i]}"; else echo "FALHA ${nomes[$i]}"; tail -8 "$F/${nomes[$i]}.log"; ruim=1; fi
done
exit $ruim
