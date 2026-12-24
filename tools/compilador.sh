#!/bin/bash
# Compila o binutils e o gcc do 68000 em .ferramentas/m68k, sem senha e sem Homebrew.
# Uso: make compilador. Demora alguns minutos. Para desfazer: apague .ferramentas/m68k.
set -euo pipefail
R="$(cd "$(dirname "$0")/.." && pwd)"; F="$R/.ferramentas"; P="$F/m68k"; mkdir -p "$F/bin"
BV=2.45; GV=15.2.0; N=$(( $(getconf _NPROCESSORS_ONLN) * 2 / 3 )); [ "$N" -ge 1 ] || N=1
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT; cd "$T"
G=https://ftp.gnu.org/gnu
curl -fsSL --retry 3 -o b.txz "$G/binutils/binutils-$BV.tar.xz" & p1=$!
curl -fsSL --retry 3 -o g.txz "$G/gcc/gcc-$GV/gcc-$GV.tar.xz" & p2=$!
wait $p1; wait $p2
shasum -a 256 b.txz g.txz
shasum -a 256 -c - <<S
c50c0e7f9cb188980e2cc97e4537626b1672441815587f1eab69d2a1bfbef5d2  b.txz
438fd996826b0c82485a29da03a72d71d6e3541a83ec702df4271f6fe025d24e  g.txz
S
tar xf b.txz & p1=$!; tar xf g.txz & p2=$!; wait $p1; wait $p2
(cd "gcc-$GV" && ./contrib/download_prerequisites) &
p2=$!
mkdir bb gb; cd bb
"../binutils-$BV/configure" --target=m68k-elf --prefix="$P" --disable-nls --disable-werror --disable-gprofng --with-system-zlib --without-zstd
make -j"$N" MAKEINFO=true; make install MAKEINFO=true
for x in "$P"/bin/*; do ln -sf "$x" "$F/bin/"; done
echo "binutils pronto"; wait $p2; cd ../gb
"../gcc-$GV/configure" --target=m68k-elf --prefix="$P" --enable-languages=c --disable-nls --disable-werror --disable-shared --disable-threads --disable-libssp --disable-multilib --without-headers --with-system-zlib --without-zstd --without-isl
make -j"$N" all-gcc MAKEINFO=true; make install-gcc MAKEINFO=true
for x in "$P"/bin/*; do ln -sf "$x" "$F/bin/"; done
echo "gcc pronto"
