from html import escape
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterable, Mapping

from markdown import markdown
from PySide6 import QtWidgets as QW
from PySide6.QtCore import Qt

if TYPE_CHECKING:
    from done_that.core.components.contribution import Contribution

    from .translations import UiTranslations


def _rich_text_label(content: str, *, wrap: bool) -> QW.QLabel:
    label = QW.QLabel(content)
    label.setTextFormat(Qt.TextFormat.RichText)
    label.setTextInteractionFlags(
        Qt.TextInteractionFlag.LinksAccessibleByMouse
        | Qt.TextInteractionFlag.LinksAccessibleByKeyboard
    )
    label.setWordWrap(wrap)
    return label


def markdown_label(content: str, *, wrap: bool = True) -> QW.QLabel:
    label = _rich_text_label(markdown(content), wrap=wrap)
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
    label = _rich_text_label(" · ".join(links), wrap=True)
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
    layout.setHorizontalSpacing(12)
    layout.setVerticalSpacing(8)
    layout.setColumnStretch(2, 1)

    row = 0
    for title, entries in sections:
        heading = QW.QLabel(title)
        heading.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(heading, row, 0, 1, 3)
        row += 1
        for contribution in entries:
            type_label = QW.QLabel(
                ui.text(f"contribution_{contribution.contribution_type.value}")
            )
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
