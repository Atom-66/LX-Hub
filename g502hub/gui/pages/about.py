"""ABOUT & DIAGNOSTICS page: brand info, credits, license, and full hardware diagnostics."""

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QScrollArea,
                               QVBoxLayout, QWidget)

from ... import about, diagnostics
from .. import theme
from ..widgets import FlowLayout, heading, muted
from . import Page


def _label(text, name=None, size=None, weight=None, spacing=None, color=None):
    label = QLabel(text)
    label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
    label.setWordWrap(True)
    if name:
        label.setObjectName(name)
    style = []
    if size:
        style.append(f"font-size: {size}px;")
    if weight:
        style.append(f"font-weight: {weight};")
    if spacing:
        style.append(f"letter-spacing: {spacing}px;")
    if color:
        style.append(f"color: {color};")
    if style:
        label.setStyleSheet(" ".join(style))
    return label


class AboutPage(Page):
    needs_mouse = False
    icon = "about"

    @property
    def title(self):
        return self.tr("ABOUT")

    def __init__(self, *args):
        super().__init__(*args)
        self.center = QScrollArea()
        self.center.setWidgetResizable(True)
        self.center.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inner = QWidget()
        col = QVBoxLayout(inner)
        col.setContentsMargins(24, 32, 24, 28)
        col.setSpacing(10)
        col.addStretch(1)
        col.addWidget(_label(about.APP_NAME.upper(), size=32, weight=800, spacing=5))
        col.addWidget(_label(about.TAGLINE, "Muted", size=14))
        col.addSpacing(14)
        col.addWidget(_label(self.tr("MAINTAINED BY"), "Heading"))
        col.addWidget(_label(about.AUTHOR, size=20, weight=700, color=theme.ACCENT))
        author = "   ·   ".join(f"<a style='color:{theme.MUTED}; text-decoration:none' href='{url}'>{label}</a>"
                                for label, url in about.author_links())
        author_label = _label(author)
        author_label.setTextFormat(Qt.TextFormat.RichText)
        author_label.setOpenExternalLinks(True)
        col.addWidget(author_label)
        col.addSpacing(12)

        links_box = QWidget()
        links = FlowLayout(links_box, margin=0, spacing=8)
        for i, (label, url) in enumerate(about.links()):
            b = QPushButton(label)
            b.setObjectName("Primary" if i == 0 else "")
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setToolTip(url)
            b.clicked.connect(lambda _=False, u=url: QDesktopServices.openUrl(QUrl(u)))
            links.addWidget(b)
        col.addWidget(links_box, 0, Qt.AlignmentFlag.AlignHCenter)
        col.addSpacing(14)

        version_str = self.tr("Version {version}   ·   Free software under the GNU GPL v3 or later").format(
            version=about.VERSION)
        col.addWidget(_label(version_str, "Muted"))
        col.addSpacing(18)
        col.addWidget(_label(self.tr("BUILT ON THE WORK OF"), "Heading"))
        credits = "   ·   ".join(f"<a style='color:{theme.MUTED}; text-decoration:none' href='{url}'>{name}</a>"
                                 for name, url in about.CREDITS)
        credit_label = _label(credits)
        credit_label.setTextFormat(Qt.TextFormat.RichText)
        credit_label.setOpenExternalLinks(True)
        col.addWidget(credit_label)
        col.addSpacing(18)
        col.addWidget(_label(about.DISCLAIMER, "Faint"))
        col.addStretch(2)
        self.center.setWidget(inner)

        # Side panel: Full built-in hardware & system diagnostics
        title = QLabel(self.tr("Diagnostics"))
        title.setObjectName("Title")
        self.layout.addWidget(title)
        self.layout.addWidget(muted(self.tr(
            "Inspect connected Logitech devices, USB VID/PID, HID++ protocol, permissions and conflicts."
        ), "Faint"))

        self.diag_text = QPlainTextEdit()
        self.diag_text.setObjectName("DiagOutput")
        self.diag_text.setReadOnly(True)
        self.diag_text.setMinimumHeight(240)
        self.layout.addWidget(self.diag_text, 1)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        copy = QPushButton(self.tr("Copy report"))
        copy.setObjectName("Primary")
        copy.setCursor(Qt.CursorShape.PointingHandCursor)
        copy.clicked.connect(self._copy)
        btn_row.addWidget(copy)
        refresh_btn = QPushButton(self.tr("Refresh"))
        refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh_btn.clicked.connect(self.refresh)
        btn_row.addWidget(refresh_btn)
        btn_row.addStretch()
        self.layout.addLayout(btn_row)

        self.copied = muted("", "Faint")
        self.layout.addWidget(self.copied)

    def _report_text(self):
        data = diagnostics.collect(
            state=self.state,
            probe_live=False,
            last_errors=getattr(self.state, "last_errors", None),
        )
        return diagnostics.format_report(data)

    def refresh(self):
        self.diag_text.setPlainText(self._report_text())

    def _copy(self):
        QGuiApplication.clipboard().setText(self.diag_text.toPlainText() or self._report_text())
        self.copied.setText(self.tr("Copied anonymized report to clipboard."))
