#!/bin/bash
# Build XGate .deb package
set -e

VERSION="1.0.1"
PKG_NAME="xgate"
ARCH="all"
BUILD_DIR="/tmp/xgate-deb-build"
OUTPUT_DIR="/home/z/my-project/XGate"

echo "=== Building XGate .deb package v${VERSION} ==="

# Clean old build
rm -rf "${BUILD_DIR}"
mkdir -p "${BUILD_DIR}/xgate_${VERSION}_${ARCH}/DEBIAN"
mkdir -p "${BUILD_DIR}/xgate_${VERSION}_${ARCH}/opt/xgate/game"
mkdir -p "${BUILD_DIR}/xgate_${VERSION}_${ARCH}/opt/xgate/levels"
mkdir -p "${BUILD_DIR}/xgate_${VERSION}_${ARCH}/usr/share/applications"
mkdir -p "${BUILD_DIR}/xgate_${VERSION}_${ARCH}/usr/local/bin"

# Copy game files
cp /home/z/my-project/XGate/main.py "${BUILD_DIR}/xgate_${VERSION}_${ARCH}/opt/xgate/"
cp /home/z/my-project/XGate/requirements.txt "${BUILD_DIR}/xgate_${VERSION}_${ARCH}/opt/xgate/"
cp /home/z/my-project/XGate/game/*.py "${BUILD_DIR}/xgate_${VERSION}_${ARCH}/opt/xgate/game/"
cp /home/z/my-project/XGate/levels/*.py "${BUILD_DIR}/xgate_${VERSION}_${ARCH}/opt/xgate/levels/"

# Create launcher script with proper error handling
cat > "${BUILD_DIR}/xgate_${VERSION}_${ARCH}/usr/local/bin/xgate" << 'LAUNCHER'
#!/bin/bash
# XGate Launcher
set -e

# Ensure python3 exists
if ! command -v python3 &>/dev/null; then
    echo "ERROR: python3 is not installed."
    echo "Install it with: sudo apt install python3"
    exit 1
fi

# Check pygame
if ! python3 -c "import pygame" 2>/dev/null; then
    echo "pygame is not installed. Attempting to install..."
    # Try pip install methods
    if python3 -m pip install --user pygame 2>/dev/null; then
        echo "pygame installed via pip (user)."
    elif python3 -m pip install pygame 2>/dev/null; then
        echo "pygame installed via pip."
    else
        echo ""
        echo "Could not auto-install pygame. Try one of:"
        echo "  sudo apt install python3-pygame"
        echo "  pip3 install pygame"
        echo "  python3 -m pip install --user pygame"
        exit 1
    fi
fi

# Make sure user site-packages are on PATH if using --user
PYTHONPATH="$(python3 -m site --user-site 2>/dev/null):${PYTHONPATH:-}"
export PYTHONPATH

cd /opt/xgate
exec python3 /opt/xgate/main.py "$@"
LAUNCHER
chmod 755 "${BUILD_DIR}/xgate_${VERSION}_${ARCH}/usr/local/bin/xgate"

# Create .desktop entry
cat > "${BUILD_DIR}/xgate_${VERSION}_${ARCH}/usr/share/applications/xgate.desktop" << DESKTOP
[Desktop Entry]
Name=XGate
Comment=A 2D Top-Down Maze Shooter
Exec=/usr/local/bin/xgate
Icon=/opt/xgate/icon.png
Terminal=false
Type=Application
Categories=Game;ActionGame;
Keywords=game;maze;shooter;
DESKTOP

# Create control file - minimal deps to avoid triggering system package issues
DEB_SIZE=$(du -sk "${BUILD_DIR}/xgate_${VERSION}_${ARCH}" | cut -f1)
cat > "${BUILD_DIR}/xgate_${VERSION}_${ARCH}/DEBIAN/control" << CONTROL
Package: ${PKG_NAME}
Version: ${VERSION}
Section: games
Priority: optional
Architecture: ${ARCH}
Depends: python3 (>= 3.8)
Maintainer: TheOnly-Coder
Description: XGate - A 2D Top-Down Maze Shooter
 Navigate through mazes, activate switches to open doors,
 and shoot enemies in this top-down action game.
 Features ice-like movement physics, multiple enemy types,
 and challenging level design.
CONTROL

# Build the .deb
echo "Building .deb package..."
dpkg-deb --build --root-owner-group "${BUILD_DIR}/xgate_${VERSION}_${ARCH}" "${OUTPUT_DIR}/xgate_${VERSION}_${ARCH}.deb"

echo ""
echo "=== Build complete ==="
echo "Package: ${OUTPUT_DIR}/xgate_${VERSION}_${ARCH}.deb"
echo "Size: $(du -h "${OUTPUT_DIR}/xgate_${VERSION}_${ARCH}.deb" | cut -f1)"
echo ""
echo "To install: sudo dpkg -i xgate_${VERSION}_${ARCH}.deb"
echo "Then run:  xgate"
echo ""
echo "NOTE: pygame is required. Install it with:"
echo "  sudo apt install python3-pygame"
echo "  OR: pip3 install pygame"

# Cleanup
rm -rf "${BUILD_DIR}"
