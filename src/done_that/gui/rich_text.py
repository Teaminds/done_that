import re
from html import escape
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterable, Mapping

from markdown import markdown
from PySide6 import QtWidgets as QW
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QPalette

from .style import section_heading

LINK_TAG = re.compile(r"<a\s[^>]*\bhref\s*=", re.IGNORECASE)

if TYPE_CHECKING:
    from done_that.core.components.contribution import Contribution

    from .translations import UiTranslations


def color_links(content: str, palette: QPalette) -> str:
    return f"<style>a {{ color: {palette.link().color().name()}; }}</style>{content}"


class RichTextLabel(QW.QLabel):
    def __init__(self, content: str, *, wrap: bool):
        super().__init__()
        self._html = content
        self.setTextFormat(Qt.TextFormat.RichText)
        if LINK_TAG.search(content):
            self.setTextInteractionFlags(
                Qt.TextInteractionFlag.LinksAccessibleByMouse
                | Qt.TextInteractionFlag.LinksAccessibleByKeyboard
            )
        self.setWordWrap(wrap)
        self._update_html()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange:
            self._update_html()

    def _update_html(self):
        self.setText(color_links(self._html, self.palette()))


def markdown_label(content: str, *, wrap: bool = True) -> QW.QLabel:
    label = RichTextLabel(markdown(content), wrap=wrap)
    label.setOpenExternalLinks(True)
    return label


def license_label(
    licenses: Mapping[str, Path | None],
    open_license: Callable[[str, Path | None], None],
    *,
    prefix: str = "",
) -> QW.QLabel:
    entries = list(licenses.items())
    links = [
        f'<a href="{index}">{escape(title)}</a>'
        for index, (title, _) in enumerate(entries)
    ]
    if prefix:
        links.insert(0, escape(prefix))
    label = RichTextLabel(" · ".join(links), wrap=True)
    label.linkActivated.connect(lambda index: open_license(*entries[int(index)]))
    return label


def make_credits_body(
    sections: Iterable[tuple[str, list["Contribution"]]],
    lang_code: str,
    ui: "UiTranslations",
    open_license: Callable[[str, Path | None], None],
    *,
    footer: QW.QWidget | None = None,
) -> QW.QWidget:
    body = QW.QWidget()
    layout = QW.QGridLayout(body)
    layout.setContentsMargins(0, 0, 0, 2)
    layout.setHorizontalSpacing(12)
    layout.setVerticalSpacing(10)
    layout.setColumnStretch(2, 1)

    row = 0
    for title, entries in sections:
        if row:
            layout.setRowMinimumHeight(row, 6)
            row += 1
        layout.addWidget(section_heading(title), row, 0, 1, 3)
        row += 1
        for contribution in entries:
            type_label = QW.QLabel(
                ui.text(f"contribution_{contribution.contribution_type.value}")
            )
            type_label.setProperty("textRole", "muted")
            type_label.setWordWrap(True)
            name = markdown_label(
                contribution.who_name.get_localized_by_code(lang_code), wrap=False
            )
            description = markdown_label(
                contribution.description.get_localized_by_code(lang_code)
            )
            if contribution.licenses:
                details = QW.QWidget()
                details_layout = QW.QVBoxLayout(details)
                details_layout.setContentsMargins(0, 0, 0, 0)
                details_layout.addWidget(description)
                details_layout.addWidget(
                    license_label(
                        contribution.licenses,
                        open_license,
                        prefix=ui.text("license_texts"),
                    )
                )
            else:
                details = description
            layout.addWidget(type_label, row, 0, Qt.AlignmentFlag.AlignTop)
            layout.addWidget(name, row, 1, Qt.AlignmentFlag.AlignTop)
            layout.addWidget(details, row, 2)
            row += 1

    if footer is not None:
        layout.addWidget(footer, row, 0, 1, 3)
        row += 1
    layout.setRowStretch(row, 1)
    return body
