from PySide6 import QtGui as QG
from PySide6 import QtWidgets as QW
from PySide6.QtCore import QRect, Qt, Signal


MODAL_PANEL_WIDTH = 840


class ModalOverlay(QW.QWidget):
    close_requested = Signal()

    def __init__(self, close_text: str):
        super().__init__()
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setObjectName("modalOverlay")
        self.setStyleSheet(
            "QWidget#modalOverlay { background-color: rgba(0, 0, 0, 110); }"
        )

        self._panel = QW.QFrame(self)
        self._panel.setAutoFillBackground(True)
        panel_layout = QW.QVBoxLayout(self._panel)

        self._close_button = QW.QToolButton()
        self._close_button.setIcon(
            self.style().standardIcon(QW.QStyle.StandardPixmap.SP_TitleBarCloseButton)
        )
        self._close_button.setToolTip(close_text)
        self._close_button.setAccessibleName(close_text)

        self._title = QW.QLabel()
        self._title.setTextFormat(Qt.TextFormat.PlainText)
        header_layout = QW.QHBoxLayout()
        header_layout.addWidget(self._title)
        header_layout.addStretch()
        header_layout.addWidget(self._close_button)
        panel_layout.addLayout(header_layout)

        self._pages = QW.QStackedWidget()
        self._pages.setSizePolicy(
            QW.QSizePolicy.Policy.Ignored, QW.QSizePolicy.Policy.Ignored
        )
        panel_layout.addWidget(self._pages, 1)
        self._previous_page: tuple[QW.QWidget, str, QW.QWidget | None] | None = None

        self._close_button.clicked.connect(self.close_requested)
        escape = QG.QShortcut(QG.QKeySequence("Esc"), self)
        escape.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        escape.activated.connect(self.close_requested)

    def show_page(self, page: QW.QWidget, title: str):
        if self._pages.indexOf(page) == -1:
            self._pages.addWidget(page)
        self._title.setText(title)
        self._pages.setCurrentWidget(page)
        self.show()
        self.fit_panel()
        self.raise_()
        self._close_button.setFocus()

    def show_subpage(self, page: QW.QWidget, title: str):
        self._previous_page = (
            self._pages.currentWidget(),
            self._title.text(),
            QW.QApplication.focusWidget(),
        )
        self.show_page(page, title)

    def close_page(self) -> QW.QWidget | None:
        page = self._pages.currentWidget()
        if self._previous_page is not None:
            previous, title, focus = self._previous_page
            self._previous_page = None
            self.show_page(previous, title)
            self.discard_page(page)
            if focus is not None:
                focus.setFocus()
            return None

        self._close_button.setFocus()
        self.hide()
        return page

    def discard_page(self, page: QW.QWidget):
        self._pages.removeWidget(page)
        page.deleteLater()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_panel()

    def fit_panel(self):
        page = self._pages.currentWidget()
        if page is None:
            return

        available = self.rect().adjusted(12, 9, -12, -9)
        panel_layout = self._panel.layout()
        margins = panel_layout.contentsMargins()  # type: ignore
        horizontal_padding = margins.left() + margins.right()
        header_size = panel_layout.sizeHint()  # type: ignore
        width = min(available.width(), MODAL_PANEL_WIDTH)
        page_height = page.heightForWidth(width - horizontal_padding)
        if page_height < 0:
            page_height = page.sizeHint().height()
        height = min(available.height(), header_size.height() + page_height)

        geometry = QRect(0, 0, width, height)
        geometry.moveCenter(available.center())
        self._panel.setGeometry(geometry)

    def mousePressEvent(self, event):
        clicked_outside = not self._panel.geometry().contains(
            event.position().toPoint()
        )
        if event.button() == Qt.MouseButton.LeftButton and clicked_outside:
            event.accept()
            self.close_requested.emit()
            return

        super().mousePressEvent(event)


class ModalScrollArea(QW.QScrollArea):
    def __init__(self, body: QW.QWidget):
        super().__init__()
        self._body = body
        self.setWidgetResizable(True)
        self.setFrameShape(QW.QFrame.Shape.NoFrame)
        self.setWidget(body)

    def sizeHint(self):
        return self._body.sizeHint()

    def heightForWidth(self, width: int):
        minimum = self._body.minimumSizeHint()
        scrollbar_width = self.verticalScrollBar().sizeHint().width()
        content_width = max(minimum.width(), width - scrollbar_width)
        height = self._body.heightForWidth(content_width)
        if height < 0:
            height = self._body.sizeHint().height()
        if width < minimum.width():
            height += self.horizontalScrollBar().sizeHint().height()
        return height
