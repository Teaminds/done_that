from PySide6 import QtGui as QG
from PySide6 import QtWidgets as QW
from PySide6.QtCore import QPointF, QRect, QRectF, QSize, Qt, Signal


MODAL_PANEL_WIDTH = 840
MODAL_CONTENT_GUTTER = 18


class CloseButton(QW.QToolButton):
    def __init__(self, close_text: str):
        super().__init__()
        self.setObjectName("modalClose")
        self.setToolTip(close_text)
        self.setAccessibleName(close_text)

    def sizeHint(self):
        return QSize(38, 38)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QG.QPainter(self)
        painter.setRenderHint(QG.QPainter.RenderHint.Antialiasing)
        pen = QG.QPen(self.palette().buttonText().color(), 1.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        center = QRectF(self.rect()).center()
        for diagonal in (QPointF(4, 4), QPointF(4, -4)):
            painter.drawLine(center - diagonal, center + diagonal)
        painter.end()


class ModalOverlay(QW.QWidget):
    close_requested = Signal()

    def __init__(self, close_text: str):
        super().__init__()
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setObjectName("modalOverlay")

        self._panel = QW.QFrame(self)
        self._panel.setObjectName("modalPanel")
        self._panel.setAutoFillBackground(True)
        panel_layout = QW.QVBoxLayout(self._panel)
        panel_layout.setContentsMargins(24, 20, 24, 20)
        panel_layout.setSpacing(16)

        self._close_button = CloseButton(close_text)

        self._title = QW.QLabel()
        self._title.setProperty("textRole", "dialog")
        self._title.setTextFormat(Qt.TextFormat.PlainText)
        self._title.setWordWrap(True)
        header_layout = QW.QHBoxLayout()
        header_layout.setSpacing(16)
        header_layout.addWidget(self._title, 1)
        header_layout.addWidget(self._close_button, 0, Qt.AlignmentFlag.AlignTop)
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
        page.setFocus(Qt.FocusReason.OtherFocusReason)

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

        self.setFocus(Qt.FocusReason.OtherFocusReason)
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

        available = self.rect().adjusted(16, 16, -16, -16)
        panel_layout = self._panel.layout()
        margins = panel_layout.contentsMargins() + self._panel.contentsMargins()  # type: ignore
        width = min(available.width(), MODAL_PANEL_WIDTH)
        content_width = width - margins.left() - margins.right()
        close_size = self._close_button.sizeHint()
        title_width = content_width - close_size.width() - 16
        header_height = max(
            self._title.heightForWidth(title_width), close_size.height()
        )
        page_height = page.heightForWidth(content_width)
        if page_height < 0:
            page_height = page.sizeHint().height()
        preferred_height = (
            margins.top()
            + header_height
            + panel_layout.spacing()
            + page_height
            + margins.bottom()
        )
        height = min(available.height(), preferred_height)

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
        self.setObjectName("modalScrollArea")
        body.setObjectName("modalScrollBody")
        self.setWidgetResizable(True)
        self.setFrameShape(QW.QFrame.Shape.NoFrame)
        self.setViewportMargins(0, 0, MODAL_CONTENT_GUTTER, 0)
        self.setWidget(body)

    def sizeHint(self):
        return self._body.sizeHint()

    def heightForWidth(self, width: int):
        minimum = self._body.minimumSizeHint()
        available_width = width - self.viewportMargins().right()
        scrollbar_width = self.verticalScrollBar().sizeHint().width()
        content_width = max(minimum.width(), available_width - scrollbar_width)
        height = self._body.heightForWidth(content_width)
        if height < 0:
            height = self._body.sizeHint().height()
        if available_width < minimum.width():
            height += self.horizontalScrollBar().sizeHint().height()
        return height
