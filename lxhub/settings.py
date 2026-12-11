"""Persistent app settings in ~/.config/lx-hub/settings.json with automatic migration from g502-hub."""

import json
import os
import shutil
from pathlib import Path

from . import brand

CONFIG_ROOT = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
DATA_ROOT = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")

LEGACY_CONFIG_DIR = CONFIG_ROOT / brand.LEGACY_SLUG
CONFIG_DIR = CONFIG_ROOT / brand.APP_SLUG
PATH = CONFIG_DIR / "settings.json"

LEGACY_DATA_DIR = DATA_ROOT / brand.LEGACY_SLUG
DATA_DIR = DATA_ROOT / brand.APP_SLUG

_cache_path = None
_cache_mtime = None
_cache_data = None


def migrate_legacy_config(src_dir=None, dst_path=None):
    """Copy settings.json from legacy ~/.config/g502-hub if LX-Hub has none yet.

    Non-destructive: leaves legacy files untouched as a safety fallback.
    Returns True if migration was performed.
    """
    src = (Path(src_dir) if src_dir is not None else LEGACY_CONFIG_DIR) / "settings.json"
    dst = Path(dst_path) if dst_path is not None else PATH
    if dst.exists() or not src.exists():
        return False
    try:
        raw = json.loads(src.read_text())
        if not isinstance(raw, dict):
            return False
        raw.setdefault("_migrated_from", brand.LEGACY_SLUG)
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_suffix(".tmp")
        tmp.write_text(json.dumps(raw, indent=2))
        tmp.replace(dst)
        return True
    except (OSError, ValueError):
        return False


def migrate_legacy_data(src_dir=None, dst_dir=None):
    """Copy backups and cached mouse photos from ~/.local/share/g502-hub to ~/.local/share/lx-hub.

    Non-destructive: only copies files that don't already exist in the destination.
    Returns the number of files migrated.
    """
    src = Path(src_dir) if src_dir is not None else LEGACY_DATA_DIR
    dst = Path(dst_dir) if dst_dir is not None else DATA_DIR
    if not src.exists():
        return 0
    copied = 0
    try:
        # Migrate backups
        old_backups = src / "backups"
        if old_backups.is_dir():
            new_backups = dst / "backups"
            new_backups.mkdir(parents=True, exist_ok=True)
            for item in old_backups.iterdir():
                if item.is_file():
                    target = new_backups / item.name
                    if not target.exists():
                        shutil.copy2(item, target)
                        copied += 1
        # Migrate cached mouse photos
        for item in src.glob("*.png"):
            dst.mkdir(parents=True, exist_ok=True)
            target = dst / item.name
            if not target.exists():
                shutil.copy2(item, target)
                copied += 1
    except OSError:
        pass
    return copied


def invalidate_cache():
    global _cache_path, _cache_mtime, _cache_data
    _cache_path = _cache_mtime = _cache_data = None


def load():
    global _cache_path, _cache_mtime, _cache_data
    if not PATH.exists():
        migrate_legacy_config()
    try:
        mtime = PATH.stat().st_mtime_ns
    except OSError:
        return {}
    if _cache_path == PATH and _cache_mtime == mtime and _cache_data is not None:
        return dict(_cache_data)
    try:
        data = json.loads(PATH.read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    _cache_path, _cache_mtime, _cache_data = PATH, mtime, dict(data)
    return data


def update(**values):
    global _cache_path, _cache_mtime, _cache_data
    data = load()
    data.update(values)
    PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2))
    tmp.replace(PATH)
    try:
        _cache_path, _cache_mtime, _cache_data = PATH, PATH.stat().st_mtime_ns, dict(data)
    except OSError:
        invalidate_cache()
