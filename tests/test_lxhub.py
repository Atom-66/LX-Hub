"""Comprehensive regression tests for LX-Hub:
- Logitech G502 X (046d:c099, profile format 4), G502 X PLUS, G502 LIGHTSPEED & legacy models
- Multi-device detection, permission errors, unsupported devices, HID++ error handling
- Settings & data migration from g502-hub -> lx-hub and legacy profile import compatibility
- Scoped udev rules verification (no global hidraw exposure)
- Built-in hardware & system diagnostics (privacy-safe)
- AppStream metadata & rebranding consistency
- Responsive UI verification across 800x600 .. 3840x2160 and sidebar collapse/expand
"""

import json
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

from g502hub import about, device, diagnostics, onboard, settings, sharing, udev
from g502hub.hidpp import CORDED, HidppError

ROOT = Path(__file__).resolve().parent.parent


class TestModelsAndProtocol(unittest.TestCase):
    def test_g502_x_wired_registered(self):
        self.assertIn(0xC099, device.MODELS)
        m = device.MODELS[0xC099]
        self.assertEqual(m.name, "G502 X")
        self.assertEqual(m.device_id, "046d:c099")
        self.assertEqual(m.photo, "x")
        self.assertEqual(m.positions, (0, 1, 2, 3, 5, 4, 10, 9, 8, 7, 6))

    def test_all_g502_variants_registered(self):
        for pid, expected_name in (
            (0xC08B, "G502 HERO"),
            (0xC332, "G502 Proteus Spectrum"),
            (0xC08D, "G502 LIGHTSPEED"),
            (0x407F, "G502 LIGHTSPEED"),
            (0xC099, "G502 X"),
            (0xC098, "G502 X LIGHTSPEED"),
            (0x409F, "G502 X LIGHTSPEED"),
            (0xC095, "G502 X PLUS"),
            (0x4099, "G502 X PLUS"),
        ):
            self.assertIn(pid, device.MODELS)
            self.assertEqual(device.MODELS[pid].name, expected_name)

    def test_g502_x_format4_255b_sector_roundtrip(self):
        # Real G502 X (046d:c099) 255-byte profile format 4 sector
        raw = bytearray(b"\xff" * 255)
        raw[0] = 1  # 1000 Hz
        raw[1] = 2  # default dpi index
        raw[2] = 0  # shift dpi index
        for i, dpi in enumerate((800, 1200, 1600, 2400, 3200)):
            raw[3 + 2 * i:5 + 2 * i] = dpi.to_bytes(2, "little")
        raw[32:36] = onboard.MouseButton(0x0001).encode()
        raw[48:52] = onboard.Special(onboard.SPECIAL_CODES["gshift"]).encode()
        raw[160:208] = b"\x00" * 48
        sealed = onboard.seal(bytes(raw))
        self.assertEqual(len(sealed), 255)
        self.assertTrue(onboard.crc_ok(sealed))

        prof = onboard.Profile.decode(sealed)
        self.assertEqual(prof.report_rate_hz, 1000)
        self.assertEqual([d for _, d in prof.dpi_levels()], [800, 1200, 1600, 2400, 3200])
        self.assertEqual(prof.buttons[4].describe(), "gshift")
        prof.name = "Gaming"
        prof.dpi[2] = 3000
        encoded = prof.encode()
        self.assertEqual(len(encoded), 255)
        self.assertTrue(onboard.crc_ok(encoded))
        prof2 = onboard.Profile.decode(encoded)
        self.assertEqual(prof2.name, "Gaming")
        self.assertEqual(prof2.dpi[2], 3000)

    def test_find_mice_multi_device_and_no_permission(self):
        fake_nodes = [
            ("/dev/hidraw6", 0xC099, "usb-0000:03:00.0-9/input1"),
            ("/dev/hidraw8", 0xC08B, "usb-0000:03:00.0-4/input1"),
        ]
        with mock.patch.object(device, "hidpp_nodes", return_value=fake_nodes):
            mice = device.find_mice()
            self.assertEqual(len(mice), 2)
            self.assertEqual({m.model.name for m in mice}, {"G502 X", "G502 HERO"})

        # Permission denied on a supported mouse raises NoPermission, not generic DeviceNotFound
        unreadable = [{
            "path": "/dev/hidraw6", "product_id": 0xC099, "name": "Logitech G502 X",
            "phys": "", "is_hidpp": True, "readable": False, "writable": False,
        }]
        with mock.patch.object(device, "hidpp_nodes", return_value=[]), \
             mock.patch.object(device, "all_vendor_hidraw_nodes", return_value=unreadable):
            with self.assertRaises(device.NoPermission):
                device.find_mouse()

        # Unsupported Logitech device (e.g. headset 046d:0aaa) raises DeviceNotFound
        headset = [{
            "path": "/dev/hidraw7", "product_id": 0x0AAA, "name": "Logitech PRO X",
            "phys": "", "is_hidpp": False, "readable": True, "writable": True,
        }]
        with mock.patch.object(device, "hidpp_nodes", return_value=[]), \
             mock.patch.object(device, "all_vendor_hidraw_nodes", return_value=headset):
            with self.assertRaises(device.DeviceNotFound):
                device.find_mouse()

    def test_hidpp_error_formatting(self):
        err = HidppError(0x08, 20, 5)
        self.assertIn("busy", str(err))
        self.assertEqual(err.code, 0x08)


class TestRebrandingMigrationAndSecurity(unittest.TestCase):
    def test_about_branding(self):
        self.assertEqual(about.APP_NAME, "LX-Hub")
        self.assertEqual(about.APP_ID, "pl.atomicmc.lxhub")
        self.assertEqual(about.GITHUB, "Atom-66")
        self.assertEqual(about.SITE, "https://atomicmc.pl")
        self.assertEqual(about.repo_url(), "https://github.com/Atom-66/LX-Hub")
        self.assertEqual(about.AUTHOR, "ATOM (Atom-66)")

    def test_udev_rule_matches_and_is_scoped(self):
        rule_text = (ROOT / "udev" / "70-lx-hub.rules").read_text()
        self.assertEqual(rule_text, udev.rule())
        self.assertIn('ATTRS{idProduct}=="c099"', rule_text)
        self.assertIn('ATTRS{idProduct}=="c095"', rule_text)
        self.assertIn('ATTRS{idProduct}=="c08d"', rule_text)
        # Must never grant blanket access to all hidraw devices
        for line in rule_text.splitlines():
            if 'SUBSYSTEM=="hidraw"' in line and not line.startswith("#"):
                self.assertTrue('046d' in line.lower(), f"Unscoped hidraw rule: {line}")

    def test_appstream_metainfo_valid_xml(self):
        meta = ROOT / "packaging" / "pl.atomicmc.lxhub.metainfo.xml"
        self.assertTrue(meta.exists())
        tree = ET.parse(meta)
        root = tree.getroot()
        self.assertEqual(root.findtext("id"), "pl.atomicmc.lxhub")
        self.assertEqual(root.findtext("name"), "LX-Hub")
        self.assertEqual(root.findtext("project_license"), "GPL-3.0-or-later")

    def test_legacy_config_and_data_migration(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            old_cfg = tmp_p / "old_cfg"
            old_cfg.mkdir()
            (old_cfg / "settings.json").write_text(json.dumps({"language": "pl", "osd": False}))
            new_cfg = tmp_p / "new_cfg" / "settings.json"

            migrated = settings.migrate_legacy_config(src_dir=old_cfg, dst_path=new_cfg)
            self.assertTrue(migrated)
            data = json.loads(new_cfg.read_text())
            self.assertEqual(data["language"], "pl")
            self.assertEqual(data["osd"], False)
            self.assertEqual(data["_migrated_from"], "g502-hub")
            # Second call is a no-op
            self.assertFalse(settings.migrate_legacy_config(src_dir=old_cfg, dst_path=new_cfg))

            # Data migration (backups + photos)
            old_data = tmp_p / "old_data"
            (old_data / "backups").mkdir(parents=True)
            (old_data / "backups" / "onboard-test.json").write_text("{}")
            (old_data / "g502-hero.png").write_bytes(b"PNG")
            new_data = tmp_p / "new_data"
            count = settings.migrate_legacy_data(src_dir=old_data, dst_dir=new_data)
            self.assertEqual(count, 2)
            self.assertTrue((new_data / "backups" / "onboard-test.json").exists())
            self.assertTrue((new_data / "g502-hero.png").exists())

    def test_legacy_profile_import_compatibility(self):
        raw = bytearray(b"\xff" * 255)
        raw[0] = 1
        raw[3:5] = (1600).to_bytes(2, "little")
        raw[160:208] = b"\x00" * 48
        prof = onboard.Profile.decode(onboard.seal(bytes(raw)))
        exported = json.loads(sharing.export(prof, "046d:c099"))
        self.assertEqual(exported["format"], "lx-hub-profile")
        # Simulate legacy g502-hub-profile file
        exported["format"] = "g502-hub-profile"
        loaded, notes = sharing.load(json.dumps(exported), "046d:c099", 255)
        self.assertEqual(loaded.dpi[0], 1600)
        self.assertEqual(notes, [])

    def test_diagnostics_report_anonymized(self):
        data = diagnostics.collect(state=None, probe_live=False)
        report = diagnostics.format_report(data)
        self.assertIn("LX-Hub", report)
        self.assertIn("Logitech HIDRAW interfaces", report)
        # Should never include $HOME path
        self.assertNotIn(str(Path.home()), report)


class TestResponsiveUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_window_resizes_across_all_target_resolutions(self):
        from g502hub.gui.app import MainWindow
        from g502hub.gui.pages.about import AboutPage
        from g502hub.gui.pages.profiles import ProfilesPage
        from g502hub.gui.pages.settings import SettingsPage

        with mock.patch("g502hub.gui.state.MouseState.start"), \
             mock.patch("g502hub.gui.rules_engine.RulesEngine.start"):
            win = MainWindow()
            try:
                win.show()
                self.app.processEvents()

                # Minimum size must fit inside 800x600
                self.assertLessEqual(win.minimumWidth(), 800)
                self.assertLessEqual(win.minimumHeight(), 600)

                resolutions = [
                    (800, 600), (1024, 768), (1280, 720), (1366, 768),
                    (1920, 1080), (2560, 1440), (3840, 2160),
                ]
                for w, h in resolutions:
                    win.resize(w, h)
                    self.app.processEvents()
                    self.assertEqual(win.width(), w, f"Window refused width {w}")
                    self.assertEqual(win.height(), h, f"Window refused height {h}")
                    # Check Settings and About/Diagnostics views fit inside the window
                    for page_cls in (SettingsPage, AboutPage):
                        win.open_page(page_cls)
                        self.app.processEvents()
                        self.assertLessEqual(win.side.width() + win.rail.width(), w)

                # Sidebar collapse/expand
                win.open_page(AboutPage)
                self.app.processEvents()
                self.assertTrue(win.side.isVisible())
                win._toggle_sidebar()
                self.app.processEvents()
                self.assertFalse(win.side.isVisible())
                win._toggle_sidebar()
                self.app.processEvents()
                self.assertTrue(win.side.isVisible())

                # ProfilesPage responsive 1 / 2 / 3 column grid via viewport width
                profiles_page = next(p for p in win.pages if isinstance(p, ProfilesPage))
                grid_widget = profiles_page.center.widget()
                grid_widget.reflow_for(400)
                self.assertEqual(grid_widget._cols, 1)
                grid_widget.reflow_for(700)
                self.assertEqual(grid_widget._cols, 2)
                grid_widget.reflow_for(1100)
                self.assertEqual(grid_widget._cols, 3)
            finally:
                win.state.shutdown()
                win.close()


if __name__ == "__main__":
    unittest.main()
