"""Who made this, and where to find it. Shown on the About page."""

from . import __version__

APP_NAME = "LX-Hub"
APP_SLUG = "lx-hub"
APP_ID = "pl.atomicmc.lxhub"
TAGLINE = "An unofficial Logitech G HUB alternative for Linux"
VERSION = __version__
AUTHOR = "ATOM (Atom-66)"

# Links on the About page; empty ones are hidden.
GITHUB = "Atom-66"
REPO_NAME = "LX-Hub"
REDDIT = ""
DONATE = ""
SITE = "https://atomicmc.pl"
AUTHOR_SITE = "https://atomicmc.pl"
LINKEDIN = ""

DISCLAIMER = (
    "An unofficial, independent project by ATOM (Atom-66) at atomicmc.pl, "
    "released as free software under the GNU GPL v3 or later. "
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
            ("atomicmc.pl", AUTHOR_SITE),
            ("GitHub", f"https://github.com/{GITHUB}" if GITHUB else ""),
            ("LinkedIn", LINKEDIN),
        )
        if url
    ]
