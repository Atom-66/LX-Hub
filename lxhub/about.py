"""Project identity, attribution and links shown on the About page.

All brand constants come from lxhub.brand (backed by lxhub/brand.json).
"""

from . import brand

APP_NAME = brand.APP_NAME
APP_SLUG = brand.APP_SLUG
APP_ID = brand.APP_ID
TAGLINE = brand.TAGLINE
VERSION = brand.VERSION
MAINTAINER = brand.MAINTAINER
AUTHOR = brand.MAINTAINER  # alias kept for callers expecting about.AUTHOR
ORIGINAL_PROJECT = brand.ORIGINAL_PROJECT
ORIGINAL_AUTHOR = brand.ORIGINAL_AUTHOR

# Links on the About page; empty ones are hidden.
GITHUB = brand.GITHUB_OWNER
REPO_NAME = brand.GITHUB_REPO
REDDIT = ""
DONATE = ""
SITE = brand.SITE_URL
AUTHOR_SITE = brand.SITE_URL
LINKEDIN = ""

DISCLAIMER = (
    f"{APP_NAME} is an unofficial, independent project maintained by {MAINTAINER} at {brand.SITE_DOMAIN}, "
    f"released as free software under the GNU GPL v3 or later "
    f"(based on {ORIGINAL_PROJECT}, originally authored by {ORIGINAL_AUTHOR}). "
    "Not affiliated with, endorsed or supported by Logitech. Logitech, Logitech G, G HUB, "
    "LIGHTSYNC, HERO and G502 are trademarks of Logitech Europe S.A.; Counter-Strike 2, "
    "Dota 2 and Steam are trademarks of Valve Corporation. The mouse photo is Logitech's, "
    "downloaded from logitechg.com on first start."
)

# Projects whose public code and notes on Logitech's HID++ protocol helped map the mouse
# (see docs/protocol.md for the exact references)
CREDITS = [
    ("libratbag", "https://github.com/libratbag/libratbag"),
    ("Solaar", "https://github.com/pwr-Solaar/Solaar"),
    ("cvuchener/hidpp", "https://github.com/cvuchener/hidpp"),
    ("OpenRGB", "https://gitlab.com/CalcProgrammer1/OpenRGB"),
    ("Linux hid-logitech-hidpp", "https://github.com/torvalds/linux"),
]


def repo_url():
    return f"https://github.com/{GITHUB}/{REPO_NAME}" if GITHUB else ""


def links():
    """(label, url) for the About page, only the ones that are set."""
    out = [("Website", SITE)] if SITE else []
    if GITHUB:
        out += [("Source code", repo_url()), ("Report a bug", repo_url() + "/issues")]
    if REDDIT:
        out.append(("Reddit", f"https://www.reddit.com/user/{REDDIT}"))
    if DONATE:
        out.append(("Support the project", DONATE))
    return out


def author_links():
    """(label, url) for the current maintainer."""
    return [
        (label, url)
        for label, url in (
            (brand.SITE_DOMAIN, AUTHOR_SITE),
            ("GitHub", f"https://github.com/{GITHUB}" if GITHUB else ""),
            ("LinkedIn", LINKEDIN),
        )
        if url
    ]
