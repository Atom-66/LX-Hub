#!/bin/sh
# Add LX-Hub to the application menu, running it from this checkout.
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd)
data="${XDG_DATA_HOME:-$HOME/.local/share}"
dest="$data/applications/pl.atomicmc.lxhub.desktop"
icon_dir="$data/icons/hicolor/scalable/apps"
mkdir -p "$(dirname "$dest")" "$icon_dir"
cp "$repo/g502hub/gui/assets/lx-hub.svg" "$icon_dir/pl.atomicmc.lxhub.svg"
rm -f "$data/applications/g502-hub.desktop"
cat > "$dest" <<ENTRY
[Desktop Entry]
Type=Application
Name=LX-Hub
GenericName=Mouse Settings
Comment=DPI, lighting, buttons, macros and profiles for Logitech G502 mice on Linux
Exec=env "PYTHONPATH=$repo" python3 -m g502hub.gui
Icon=pl.atomicmc.lxhub
Terminal=false
Categories=Settings;HardwareSettings;
Keywords=logitech;g502;g502x;mouse;dpi;rgb;ghub;lxhub;
StartupWMClass=pl.atomicmc.lxhub
ENTRY
echo "Installed $dest"
