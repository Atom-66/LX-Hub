# LX-Hub

An unofficial, native Linux alternative to Logitech G HUB for the Logitech G502 mouse family.

Maintained by **ATOM (`Atom-66`)** · [atomicmc.pl](https://atomicmc.pl) · [github.com/Atom-66/LX-Hub](https://github.com/Atom-66/LX-Hub)

## Supported mice

| Model | USB PID (cable) | Wireless / Receiver | Onboard profiles | RGB lighting | Battery |
|---|---|---|---|---|---|
| **Logitech G502 X** *(wired)* | `046d:c099` | — | 5 slots (format 4, 255 B) | No | No |
| **Logitech G502 X LIGHTSPEED** | `046d:c098` | `046d:409f` (`c547`, `c53a`) | 5 slots (format 3, 255 B) | No | Yes (`0x1004`) |
| **Logitech G502 X PLUS** | `046d:c095` | `046d:4099` (`c547`, `c53a`) | 5 slots (255 B) | `0x8071` (planned) | Yes (`0x1004`) |
| **Logitech G502 HERO** | `046d:c08b` | — | 5 slots (format 2, 255 B) | Yes (`0x8070`, 2 zones) | No |
| **Logitech G502 LIGHTSPEED** | `046d:c08d` | `046d:407f` (`c539`, `c53a`) | 5 slots (255 B) | Yes (`0x8070`, 2 zones) | Yes (`0x1004`) |
| **Logitech G502 Proteus Spectrum** | `046d:c332` | — | 3 slots (format 2, 256 B) | Yes (`0x8070`, 2 zones) | No |

> **Note**: LX-Hub dynamically adapts its interface to the real HID++ capabilities reported by the connected mouse. Features not physically present on a model (such as RGB or battery on the wired G502 X) or not yet implemented (such as `0x8071` RGB on G502 X PLUS) are never faked.

## Features

- **Direct HID++ 2.0 / 4.2 communication** over `/dev/hidraw*` without running the GUI as root (scoped `uaccess` udev rules in `udev/70-lx-hub.rules`).
- **Onboard memory & profiles**: edit, name, enable/disable, copy, export/import (`.g502profile`), reset to factory, and automatic full-memory backups before the first write.
- **Sensitivity & polling rate**: up to 5 DPI levels (100–25,600 DPI), default & sniper (DPI-shift) level, and 125/250/500/1000 Hz report rate.
- **Buttons & G-Shift**: primary and G-Shift layers, mouse buttons, scroll/tilt, keyboard combos, media keys, toggles, and macros.
- **Macros**: onboard macros (stored in flash) and app-run macros (text typing, hold-to-repeat, sequence on press/hold/release).
- **Games & apps**: automatic profile/lighting switching for Steam/Proton games, active windows, and playing media.
- **Live lighting** (on RGB models): screen sampler, audio visualizer, color wave, DPI colors, CS2/Dota 2 GSI, and Proton LIGHTSYNC bridge.
- **Responsive UI**: scales cleanly from `800×600` to `3840×2160` and HiDPI (100%–200%) with a collapsible, resizable side panel and multi-device switcher.
- **Built-in Diagnostics**: inspect all connected Logitech USB/HID/hidraw devices, VID/PID, permissions, HID++ protocol version, feature table, conflicting daemons (`ratbagd`, `piper`, `solaar`), and copy an anonymized bug report.
- **Automatic migration**: existing `g502-hub` settings (`~/.config/g502-hub`) and backups/photos (`~/.local/share/g502-hub`) are automatically migrated to `~/.config/lx-hub` and `~/.local/share/lx-hub`.

## Running from source

```bash
git clone https://github.com/Atom-66/LX-Hub && cd LX-Hub

# Install udev rules (once, for non-root access to supported Logitech mice)
sudo install -m644 udev/70-lx-hub.rules /etc/udev/rules.d/70-lx-hub.rules
sudo udevadm control --reload && sudo udevadm trigger --subsystem-match=hidraw

# Run GUI
python3 -m lxhub.gui

# Or CLI
python3 -m lxhub.cli devices
python3 -m lxhub.cli info
python3 -m lxhub.cli profiles
python3 -m lxhub.cli diagnose
```

## Installing

```bash
sh install.sh
```

Or install as a Python package (`lxhub` / `lxhub-gui` executables):

```bash
pip install -e ".[gui]"
```

## Conflicts

Close **Piper** / stop **`ratbagd`** while using LX-Hub, as `ratbagd` can overwrite the mouse's onboard G-Shift layer. Running **Solaar** simultaneously may also compete for HID++ access on wireless receivers.

## License & Credits

GNU General Public License v3.0 or later ([LICENSE](LICENSE)). LX-Hub is maintained by ATOM (`Atom-66`) and is based on G502 Hub, originally authored by Ahmed Saad. See [NOTICE.md](NOTICE.md) for upstream attribution and credits to `libratbag`, `Solaar`, `cvuchener/hidpp`, `OpenRGB`, and the Linux `hid-logitech-hidpp` driver.
