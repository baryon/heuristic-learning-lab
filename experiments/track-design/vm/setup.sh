#!/usr/bin/env bash
# Ubuntu 26.04 x86-64. Extract into a new directory. No system install.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
mkdir "${1:?pass a new runtime directory}"
cd "$1"
mkdir tools
cd tools
declare -a packages
while read -r h label pkg label2 ver;do
  packages+=("$pkg=$ver")
done < "$here/packages.txt"
apt-get download "${packages[@]}"
for f in *.deb;do
  grep -q "^$(sha256sum "$f" |cut -d' ' -f1) " "$here/packages.txt"
  dpkg-deb -x "$f" .
done
cd ..
python3 -ISB "$here/machine.py" "$PWD"
