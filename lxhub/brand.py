"""Single source of truth for LX-Hub brand, identity, packaging and upstream attribution metadata.

All components (GUI, CLI, D-Bus/KWin, udev, GSI, LIGHTSYNC bridge, updater, diagnostics,
packaging checks and probe tools) read from lxhub/brand.json via this module.
"""

from __future__ import annotations

import json
from pathlib import Path

BRAND_JSON = Path(__file__).with_name("brand.json")
META: dict = json.loads(BRAND_JSON.read_text(encoding="utf-8"))

APP_NAME: str = META["app_name"]
APP_SLUG: str = META["app_slug"]
PACKAGE_NAME: str = META["package_name"]
CLI_NAME: str = META["cli_name"]
GUI_CLI_NAME: str = META["gui_cli_name"]
APP_ID: str = META["app_id"]
DEVELOPER_ID: str = META["developer_id"]
DBUS_CONTEXT_IFACE: str = META["dbus_context_iface"]
KWIN_PLUGIN: str = META["kwin_plugin"]
UDEV_RULE_NAME: str = META["udev_rule_name"]
VERSION: str = META["version"]
LICENSE_SPDX: str = META["license_spdx"]
TAGLINE: str = META["tagline"]

MAINTAINER: str = META["maintainer"]
MAINTAINER_HANDLE: str = META["maintainer_handle"]
ORIGINAL_PROJECT: str = META["original_project"]
ORIGINAL_AUTHOR: str = META["original_author"]

GITHUB_OWNER: str = META["github_owner"]
GITHUB_REPO: str = META["github_repo"]
SITE_URL: str = META["site_url"]
SITE_DOMAIN: str = META["site_domain"]
INSTALL_SCRIPT_URL: str = META["install_script_url"]
AUR_PACKAGE: str = META["aur_package"]
AUR_TRUSTED_MAINTAINERS: tuple[str, ...] = tuple(META["aur_trusted_maintainers"])

PROFILE_FORMAT: str = META["profile_format"]
GSI_TOKEN: str = META["gsi_token"]
GSI_CFG_NAME: str = META["gsi_cfg_name"]
LIGHTSYNC_FOLDER: str = META["lightsync_folder"]
LIGHTSYNC_MARKER: str = META["lightsync_marker"]
LIGHTSYNC_BACKUP_SUFFIX: str = META["lightsync_backup_suffix"]
REPORT_FILE: str = META["report_file"]
BUTTONS_FILE: str = META["buttons_file"]

# Legacy identifiers kept strictly for one-way user data migration & cleanup
LEGACY_SLUG: str = META["legacy_slug"]
LEGACY_PROFILE_FORMATS: tuple[str, ...] = tuple(META["legacy_profile_formats"])
LEGACY_UDEV_RULE_NAME: str = META["legacy_udev_rule_name"]
LEGACY_DESKTOP_FILE: str = META["legacy_desktop_file"]
LEGACY_LIGHTSYNC_MARKER: str = META["legacy_lightsync_marker"]
LEGACY_LIGHTSYNC_FOLDER: str = META["legacy_lightsync_folder"]
LEGACY_LIGHTSYNC_BACKUP_SUFFIX: str = META["legacy_lightsync_backup_suffix"]

DESKTOP_FILE: str = f"{APP_ID}.desktop"
METAINFO_FILE: str = f"{APP_ID}.metainfo.xml"
ICON_NAME: str = APP_ID
ICON_ASSET: str = f"{APP_SLUG}.svg"
UDEV_RULE_PATH: str = f"/etc/udev/rules.d/{UDEV_RULE_NAME}"
PACKAGED_UDEV_RULE_PATH: str = f"/usr/lib/udev/rules.d/{UDEV_RULE_NAME}"
LEGACY_UDEV_RULE_PATHS: tuple[str, ...] = (
    f"/etc/udev/rules.d/{LEGACY_UDEV_RULE_NAME}",
    f"/usr/lib/udev/rules.d/{LEGACY_UDEV_RULE_NAME}",
)


def repo_url() -> str:
    return f"https://github.com/{GITHUB_OWNER}/{GITHUB_REPO}" if GITHUB_OWNER else ""


def issues_url() -> str:
    base = repo_url()
    return f"{base}/issues" if base else ""


def releases_api_url() -> str:
    return f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/releases/latest"


def user_agent() -> str:
    return f"{APP_SLUG}/{VERSION}"
