"""Automated brand-hygiene and central-metadata consistency tests for LX-Hub.

Detects unwanted remnants of the previous brand/author/email/identifiers across the
repository while explicitly allowing:
  1. Legally/licensingly required upstream authorship attribution (GPL-3.0-or-later).
  2. Explicit one-way user-data migration and legacy cleanup paths.
  3. The central metadata file (lxhub/brand.json) and this test file itself.

Runs cleanly under both `pytest` and `python3 -m unittest`.
"""

from __future__ import annotations

import os
import re
import tomllib
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from lxhub import about, brand, context, lightsync_bridge, settings, sharing, udev
from lxhub.effects import gsi
from lxhub.gui import updates

ROOT = Path(__file__).resolve().parent.parent

SKIP_DIRS = {".git", ".vscode", ".idea", "__pycache__", ".pytest_cache", "build", "dist", ".venv", "lxhub.egg-info"}
BINARY_SUFFIXES = {".qm", ".webp", ".png", ".jpg", ".woff2", ".pyc", ".dll", ".so"}

# Patterns that must NEVER appear anywhere in the repository (except this test's own definitions)
STRICT_FORBIDDEN = [
    re.compile(r"pixelcreatures", re.I),
    re.compile(r"wkra@", re.I),
    re.compile(r"io\.github\.g502hub", re.I),
    re.compile(r"/home/[a-zA-Z0-9._-]+", re.I),
    re.compile(r"/Users/[a-zA-Z0-9._-]+", re.I),
]

# Legacy brand / package terms allowed ONLY in explicitly justified files below
LEGACY_BRAND_RE = re.compile(r"\b(g502hub|g502-hub|g502 hub)\b", re.I)

# Files where legacy brand terms are permitted, with explicit justification
ALLOWED_LEGACY_FILES = {
    # Central metadata defining original_project and legacy_* migration keys
    "lxhub/brand.json",
    # Upstream GPL-3.0-or-later attribution notices (legally/licensingly required)
    "NOTICE.md",
    "README.md",
    "website/legal.html",
    # One-way legacy user data / config / autostart / udev / profile migration
    "lxhub/settings.py",
    "tools/install-desktop.sh",
    "tools/new_mouse.py",
    # Tests specifically verifying legacy migration and brand hygiene
    "tests/test_lxhub.py",
    "tests/test_system.py",
    "tests/test_branding.py",
}

# Previous author's name allowed ONLY in legally/licensingly required attribution & metadata
ORIGINAL_AUTHOR_RE = re.compile(r"\bAhmed\s+Saad\b", re.I)
ALLOWED_AUTHOR_FILES = {
    "lxhub/brand.json",
    "NOTICE.md",
    "README.md",
    "pyproject.toml",
    "website/legal.html",
    "tests/test_branding.py",
}


def _iter_text_files():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fn in sorted(filenames):
            p = Path(dirpath) / fn
            if p.suffix.lower() in BINARY_SUFFIXES:
                continue
            rel = p.relative_to(ROOT).as_posix()
            yield rel, p


class TestBrandHygiene(unittest.TestCase):
    def test_no_strictly_forbidden_remnants(self):
        hits = []
        for rel, path in _iter_text_files():
            if rel == "tests/test_branding.py":
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for lineno, line in enumerate(text.splitlines(), 1):
                for pat in STRICT_FORBIDDEN:
                    if pat.search(line):
                        hits.append(f"{rel}:{lineno}: matched {pat.pattern!r} -> {line.strip()[:120]}")
        self.assertEqual(hits, [], "Strictly forbidden remnants found:\n" + "\n".join(hits))

    def test_no_unjustified_legacy_brand_references(self):
        hits = []
        for rel, path in _iter_text_files():
            if rel in ALLOWED_LEGACY_FILES:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for lineno, line in enumerate(text.splitlines(), 1):
                if LEGACY_BRAND_RE.search(line):
                    hits.append(f"{rel}:{lineno}: {line.strip()[:120]}")
        self.assertEqual(hits, [], "Unjustified legacy brand references found:\n" + "\n".join(hits))

    def test_original_author_only_in_attribution_files(self):
        hits = []
        for rel, path in _iter_text_files():
            if rel in ALLOWED_AUTHOR_FILES:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for lineno, line in enumerate(text.splitlines(), 1):
                if ORIGINAL_AUTHOR_RE.search(line):
                    hits.append(f"{rel}:{lineno}: {line.strip()[:120]}")
        self.assertEqual(hits, [], "Original author referenced outside attribution files:\n" + "\n".join(hits))

    def test_compiled_translations_contain_no_legacy_brand(self):
        tdir = ROOT / "lxhub" / "gui" / "translations"
        for qm in sorted(tdir.glob("*.qm")):
            raw = qm.read_bytes()
            # Qt .qm stores UTF-16BE strings for translations and UTF-8 for source
            self.assertNotIn(b"G502 Hub", raw, f"{qm.name} still contains 'G502 Hub' (UTF-8)")
            self.assertNotIn("G502 Hub".encode("utf-16be"), raw, f"{qm.name} still contains 'G502 Hub' (UTF-16BE)")


class TestCentralBrandConsistency(unittest.TestCase):
    def test_runtime_modules_match_brand_json(self):
        self.assertEqual(about.APP_NAME, brand.APP_NAME)
        self.assertEqual(about.APP_SLUG, brand.APP_SLUG)
        self.assertEqual(about.APP_ID, brand.APP_ID)
        self.assertEqual(about.VERSION, brand.VERSION)
        self.assertEqual(about.MAINTAINER, brand.MAINTAINER)
        self.assertEqual(about.ORIGINAL_AUTHOR, brand.ORIGINAL_AUTHOR)
        self.assertEqual(about.repo_url(), brand.repo_url())

        self.assertEqual(context.CONTEXT_IFACE, brand.DBUS_CONTEXT_IFACE)
        self.assertEqual(context.KWIN_PLUGIN, brand.KWIN_PLUGIN)
        self.assertIn(brand.DBUS_CONTEXT_IFACE, context.kwin_script_source(":1.42"))

        self.assertEqual(settings.CONFIG_DIR.name, brand.APP_SLUG)
        self.assertEqual(settings.DATA_DIR.name, brand.APP_SLUG)
        self.assertEqual(sharing.FORMAT, brand.PROFILE_FORMAT)
        self.assertEqual(gsi.TOKEN, brand.GSI_TOKEN)
        self.assertEqual(gsi.CFG_NAME, brand.GSI_CFG_NAME)
        self.assertEqual(lightsync_bridge.FOLDER, brand.LIGHTSYNC_FOLDER)
        self.assertEqual(lightsync_bridge.MARKER, brand.LIGHTSYNC_MARKER)
        self.assertEqual(lightsync_bridge.BACKUP_SUFFIX, brand.LIGHTSYNC_BACKUP_SUFFIX)

        self.assertEqual(updates.LATEST_URL, brand.releases_api_url())
        self.assertIn(f"/{brand.GITHUB_OWNER}/{brand.GITHUB_REPO}/", updates.LATEST_URL)

    def test_pyproject_matches_brand_json(self):
        py = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        proj = py["project"]
        self.assertEqual(proj["name"], brand.APP_SLUG)
        self.assertEqual(proj["version"], brand.VERSION)
        self.assertEqual(proj["license"], brand.LICENSE_SPDX)
        self.assertEqual(proj["urls"]["Homepage"], brand.SITE_URL)
        self.assertEqual(proj["urls"]["Source"], brand.repo_url())
        self.assertEqual(proj["urls"]["Issues"], brand.issues_url())
        self.assertEqual(proj["scripts"], {brand.CLI_NAME: f"{brand.PACKAGE_NAME}.cli:main"})
        self.assertEqual(proj["gui-scripts"], {brand.GUI_CLI_NAME: f"{brand.PACKAGE_NAME}.gui.app:main"})
        for person in proj.get("authors", []) + proj.get("maintainers", []):
            self.assertNotIn("pixelcreatures", person.get("email", "").lower())

    def test_desktop_and_metainfo_match_brand_json(self):
        desktop = (ROOT / "packaging" / brand.DESKTOP_FILE).read_text(encoding="utf-8")
        self.assertIn(f"Name={brand.APP_NAME}", desktop)
        self.assertIn(f"Exec={brand.GUI_CLI_NAME}", desktop)
        self.assertIn(f"Icon={brand.ICON_NAME}", desktop)
        self.assertIn(f"StartupWMClass={brand.APP_ID}", desktop)

        tree = ET.parse(ROOT / "packaging" / brand.METAINFO_FILE)
        root = tree.getroot()
        self.assertEqual(root.findtext("id"), brand.APP_ID)
        self.assertEqual(root.findtext("name"), brand.APP_NAME)
        self.assertEqual(root.findtext("project_license"), brand.LICENSE_SPDX)
        self.assertEqual(root.findtext("launchable"), brand.DESKTOP_FILE)
        self.assertEqual(root.findtext("developer/name"), brand.MAINTAINER)

    def test_aur_packaging_matches_brand_json(self):
        pkgbuild = (ROOT / "packaging" / "aur" / "PKGBUILD").read_text(encoding="utf-8")
        srcinfo = (ROOT / "packaging" / "aur" / ".SRCINFO").read_text(encoding="utf-8")
        self.assertIn(f"pkgname={brand.AUR_PACKAGE}", pkgbuild)
        self.assertIn(f"pkgver={brand.VERSION}", pkgbuild)
        self.assertIn(f'url="{brand.repo_url()}"', pkgbuild)
        self.assertIn(f"pkgbase = {brand.AUR_PACKAGE}", srcinfo)
        self.assertIn(f"pkgver = {brand.VERSION}", srcinfo)
        self.assertIn(f"url = {brand.repo_url()}", srcinfo)

    def test_udev_and_wrangler_match_brand_json(self):
        rule_file = ROOT / "udev" / brand.UDEV_RULE_NAME
        self.assertEqual(rule_file.read_text(encoding="utf-8"), udev.rule())
        wrangler = (ROOT / "wrangler.jsonc").read_text(encoding="utf-8")
        self.assertIn(brand.SITE_DOMAIN, wrangler)


if __name__ == "__main__":
    unittest.main()
