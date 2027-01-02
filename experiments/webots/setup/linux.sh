#!/usr/bin/env bash
# Ubuntu 26.04 amd64, unprivileged. Requires git, apt lists, curl, python3-venv,
# xauth, x11-xkb-utils, xkb-data, libseccomp2 and a Mesa software renderer.
set -euo pipefail
lab=$(cd "$(dirname "$0")/.." && pwd)
dest=${1:?pass the path of a new directory}
mkdir "$dest"
cd "$dest"
here=$PWD
git init -q upstream
git -C upstream remote add origin https://github.com/Gelmezon/hl-driving.git
git -C upstream fetch --depth=1 origin a3221527030f01614720f0ba94da8bd1d80275fc
git -C upstream checkout -q --detach FETCH_HEAD
(cd upstream && sha256sum -c "$lab/pinned.sha256")
export HOME="$here/home" UV_CACHE_DIR="$here/cache" UV_PYTHON_INSTALL_DIR="$here/uv-py"
export UV_PYTHON_BIN_DIR="$here/uv-bin" UV_NATIVE_TLS=1
mkdir -m700 "$HOME"
python3 -m venv env
env/bin/python -m pip install --no-cache-dir --disable-pip-version-check 'uv==0.14.0'
env/bin/uv python install 3.9.25
env/bin/uv venv --python 3.9.25 run-env
env/bin/uv pip install --python run-env/bin/python -r upstream/requirements.txt
curl -fsSL --retry 2 https://github.com/cyberbotics/webots/releases/download/R2027a/webots_2027a_amd64.deb -o webots.deb
echo 'aeffbd9924152f5c18554027d131ba3b7a424e04892adffe8eac29cb1a3646cf  webots.deb' | sha256sum -c
mkdir tools
dpkg-deb -x webots.deb tools
cd tools
declare -a packages
while read -r hash label pkg label2 ver; do
    packages+=("$pkg=$ver")
done < "$lab/setup/dependencies.txt"
apt-get download "${packages[@]}"
for f in *.deb; do
    hash=$(sha256sum "$f" | cut -d' ' -f1)
    grep -q "^$hash " "$lab/setup/dependencies.txt"
    dpkg-deb -x "$f" .
done
cd "$here"
export PATH="$here/tools/usr/bin:$here/run-env/bin:/usr/bin:/bin"
export LD_LIBRARY_PATH="$here/tools/usr/lib/x86_64-linux-gnu"
export WEBOTS_BIN="$here/tools/usr/local/webots/webots"
xvfb-run -a "$WEBOTS_BIN" --version
python -IB "$lab/source.py" upstream --archive inputs-a322152.zip
python -IB "$lab/audit.py" --checkout upstream
