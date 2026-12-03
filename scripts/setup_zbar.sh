#!/bin/bash
set -eu

if [[ "$(uname -s)" != Linux || "$(uname -m)" != aarch64 ]]; then
    echo "Run barcode setup on the Arm64 target board." >&2
    exit 1
fi

if python3 -c 'import zbar; zbar.ImageScanner()' 2>/dev/null; then
    echo "ZBar Python bindings are available."
    exit 0
fi

# Meson installs the extension for the board's Python interpreter.
# Reuse a local source tree for boards without network access.
cd "$(dirname "$0")/.."
if [[ ! -d zbar ]]; then
    git clone --depth 1 --branch 0.23.95 https://github.com/mchehab/zbar.git zbar
fi

meson setup zbar/build zbar --prefix=/usr -Dpython=python3 \
    -Dauto_features=disabled -Dlibrary_type=shared -Dvideo=false \
    -Dgtk=no -Dqt=false -Ddoc=false -Dbuild_tests=false
meson compile -C zbar/build
meson install -C zbar/build
ldconfig
python3 -c 'import zbar; zbar.ImageScanner()'
