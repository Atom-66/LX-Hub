"""Built-in hardware, HID++, permission and conflict diagnostics for LX-Hub.

Designed to produce clear, actionable diagnostics both in the GUI and CLI (`lxhub diagnose`),
with privacy-safe anonymization for bug reports (no usernames, hostnames or serial numbers).
"""

import os
import platform
import re
import sys
from pathlib import Path

from . import about, udev
from .device import (
    ALL_MODELS, MODELS, RECEIVERS, VID, DeviceAsleep, DeviceNotFound, G502, NoPermission, find_mice,
)
from .hidpp import HidppError, all_vendor_hidraw_nodes

CONFLICTING_PROCESSES = (
    ("ratbagd", "ratbagd (Piper daemon) can overwrite the mouse's onboard G-Shift layer."),
    ("piper", "Piper talks to ratbagd and may conflict with LX-Hub."),
    ("solaar", "Solaar also accesses Logitech HID++ receivers and may contend for replies."),
)


def _distro_name():
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return platform.system()


def _running_conflicts(proc="/proc"):
    found = []
    try:
        pids = [p for p in os.listdir(proc) if p.isdigit()]
    except OSError:
        return found
    running = set()
    for pid in pids:
        try:
            with open(f"{proc}/{pid}/comm", "rb") as f:
                running.add(f.read().rstrip(b"\n").decode(errors="replace"))
        except OSError:
            continue
    for name, note in CONFLICTING_PROCESSES:
        if name[:15] in running:
            found.append({"process": name, "note": note})
    return found


def _udev_status():
    expected = udev.rule()
    paths = (
        "/etc/udev/rules.d/70-lx-hub.rules",
        "/usr/lib/udev/rules.d/70-lx-hub.rules",
        "/etc/udev/rules.d/70-g502-hub.rules",
        "/usr/lib/udev/rules.d/70-g502-hub.rules",
    )
    status = "missing"
    for p in paths:
        try:
            if Path(p).read_text() == expected:
                return "current", p
            status = "old"
        except OSError:
            continue
    return status, None


def _sanitize_phys(phys):
    """Keep USB topology (usb-0000:03:00.0-9/input1) while stripping any serial-like hex tokens."""
    if not phys:
        return ""
    return re.sub(r"[0-9A-Fa-f]{10,}", "<serial>", phys)


def collect(state=None, probe_live=True, last_errors=None):
    """Collect a structured diagnostic snapshot.

    If `state` (a GUI MouseState) is passed, uses its live device info instead of opening
    hidraw directly so the GUI's worker thread is never interrupted.
    """
    try:
        from PySide6 import __version__ as pyside_version
        from PySide6.QtCore import qVersion
        qt_info = f"Qt {qVersion()}, PySide6 {pyside_version}"
    except Exception:
        qt_info = "PySide6 not loaded"

    udev_state, udev_path = _udev_status()
    nodes = all_vendor_hidraw_nodes(VID)
    hid_entries = []
    for n in nodes:
        pid = n["product_id"]
        if pid in MODELS:
            role = f"supported ({MODELS[pid].name})"
        elif pid in RECEIVERS:
            names = ", ".join(RECEIVERS[pid].keys())
            role = f"receiver ({names})"
        else:
            role = "other Logitech device"
        hid_entries.append({
            "path": n["path"],
            "vid_pid": f"{VID:04x}:{pid:04x}",
            "name": n["name"],
            "phys": _sanitize_phys(n["phys"]),
            "is_hidpp": n["is_hidpp"],
            "readable": n["readable"],
            "writable": n["writable"],
            "role": role,
        })

    supported = find_mice()
    conflicts = _running_conflicts()
    active_device = None
    reason = None

    if state is not None and state.connected:
        active_device = {
            "model": state.model,
            "name": state.name,
            "device_id": state.device_id,
            "connection": "Wireless" if state.wireless else "USB",
            "firmware": [fw for _, fw in state.firmware],
            "capabilities": dict(getattr(state, "capabilities", {}) or {}),
            "dpi_range": state.dpi_range,
            "report_rates_hz": [1000 // ms for ms in state.intervals if ms],
            "battery": state.battery,
        }
    elif probe_live and supported:
        m = supported[0]
        try:
            with G502(m.path, m.product_id, m.index) as dev:
                active_device = {
                    "model": dev.model,
                    "name": dev.name(),
                    "device_id": dev.device_id,
                    "connection": "Wireless" if dev.wireless else "USB",
                    "firmware": [fw for _, fw in dev.firmware()],
                    "capabilities": dev.capabilities(),
                    "dpi_range": dev.dpi_range(),
                    "report_rates_hz": [1000 // ms for ms in dev.report_intervals() if ms],
                    "battery": dev.battery(),
                }
        except NoPermission as e:
            reason = str(e)
        except DeviceAsleep as e:
            reason = str(e)
        except (OSError, HidppError, TimeoutError, DeviceNotFound) as e:
            reason = f"Communication error on {m.path}: {e}"

    if active_device is None and reason is None:
        if any(e["is_hidpp"] and ("supported" in e["role"] or "receiver" in e["role"])
               and not (e["readable"] and e["writable"]) for e in hid_entries):
            reason = "Supported Logitech mouse detected, but current user lacks rw permissions on /dev/hidraw* (install udev/70-lx-hub.rules)."
        elif any("supported" in e["role"] or "receiver" in e["role"] for e in hid_entries):
            reason = "Supported Logitech mouse/receiver detected, but device did not respond (asleep, out of range, or busy)."
        elif hid_entries:
            pids = ", ".join(sorted({e["vid_pid"] for e in hid_entries}))
            reason = f"Only unsupported Logitech devices detected ({pids}). Supported models: {', '.join(m.name for m in ALL_MODELS)}."
        else:
            reason = "No Logitech USB/HID devices detected on /dev/hidraw*."

    return {
        "app": f"{about.APP_NAME} {about.VERSION}",
        "app_id": about.APP_ID,
        "python": sys.version.split()[0],
        "qt": qt_info,
        "os": _distro_name(),
        "kernel": platform.release(),
        "desktop": os.environ.get("XDG_CURRENT_DESKTOP", "unknown"),
        "session": os.environ.get("XDG_SESSION_TYPE", "unknown"),
        "udev_status": udev_state,
        "udev_path": udev_path,
        "uinput_writable": os.access("/dev/uinput", os.W_OK),
        "hidraw_nodes": hid_entries,
        "supported_mice": [{"label": m.label, "vid_pid": f"{VID:04x}:{m.product_id:04x}"} for m in supported],
        "active_device": active_device,
        "conflicts": conflicts,
        "last_errors": list(last_errors or []),
        "reason": reason,
    }


def format_report(data):
    """Format diagnostic dict into a clean, privacy-safe plain-text report."""
    lines = [
        f"=== {data['app']} Diagnostics ===",
        f"System:   {data['os']} (kernel {data['kernel']})",
        f"Desktop:  {data['desktop']} ({data['session']})",
        f"Runtime:  Python {data['python']}, {data['qt']}",
        f"udev:     {data['udev_status']}" + (f" ({data['udev_path']})" if data["udev_path"] else ""),
        f"uinput:   {'writable' if data['uinput_writable'] else 'not writable'}",
        "",
        "--- Logitech HIDRAW interfaces ---",
    ]
    if not data["hidraw_nodes"]:
        lines.append("  (none)")
    else:
        for n in data["hidraw_nodes"]:
            perm = ("r" if n["readable"] else "-") + ("w" if n["writable"] else "-")
            proto = "HID++" if n["is_hidpp"] else "HID"
            lines.append(f"  {n['path']}  {n['vid_pid']}  [{proto}]  perm={perm}  {n['role']}  ({n['name']})")

    lines.append("")
    lines.append("--- Active device ---")
    dev = data["active_device"]
    if dev:
        caps = dev.get("capabilities") or {}
        lines.append(f"  Model:      {dev['model']} ({dev['device_id']}, {dev['connection']})")
        lines.append(f"  Firmware:   {', '.join(dev['firmware']) or 'unknown'}")
        if caps:
            lines.append(f"  Protocol:   HID++ {caps.get('protocol', '?')}")
            lines.append(
                f"  Onboard:    format {caps.get('profile_format', '?')}, "
                f"{caps.get('profile_count', '?')} profiles, "
                f"{caps.get('button_count', '?')} buttons, "
                f"{caps.get('sector_size', '?')} B sectors"
            )
            rgb_str = (f"yes ({caps.get('rgb_zones', 0)} zones)" if caps.get("has_rgb")
                       else "hardware present (0x8071, not yet supported)" if caps.get("rgb_unsupported_8071")
                       else "none")
            lines.append(
                f"  Features:   G-Shift={'yes' if caps.get('has_gshift') else 'no'}, "
                f"DPI-Shift={'yes' if caps.get('has_dpi_shift') else 'no'}, "
                f"RGB={rgb_str}, "
                f"Battery={'yes' if caps.get('has_battery') else 'no'}"
            )
        if dev.get("dpi_range"):
            lo, hi, step = dev["dpi_range"]
            lines.append(f"  DPI range:  {lo}-{hi} (step {step})")
        if dev.get("report_rates_hz"):
            lines.append(f"  Rates:      {', '.join(str(r) for r in dev['report_rates_hz'])} Hz")
        if dev.get("battery") is not None:
            pct, chg = dev["battery"]
            lines.append(f"  Battery:    {pct}%{' (charging)' if chg else ''}")
    else:
        lines.append("  Not connected")
        if data["reason"]:
            lines.append(f"  Reason:     {data['reason']}")

    if data["conflicts"]:
        lines.append("")
        lines.append("--- Potential conflicts ---")
        for c in data["conflicts"]:
            lines.append(f"  ! {c['process']}: {c['note']}")

    if data["last_errors"]:
        lines.append("")
        lines.append("--- Recent communication errors ---")
        for err in data["last_errors"][-10:]:
            lines.append(f"  - {err}")

    return "\n".join(lines)
