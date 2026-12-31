from PySide6 import QtWidgets as QW
from PySide6.QtCore import QEvent, QObject


class KeyboardFocus(QObject):
    def __init__(self, window: QW.QWidget):
        super().__init__(window)
        self.window = window
        self.using_keyboard = False
        app = QW.QApplication.instance()
        app.installEventFilter(self)
        app.focusChanged.connect(self._focus_changed)

    def eventFilter(self, watched, event):
        kind = event.type()
        if kind in (QEvent.Type.KeyPress, QEvent.Type.ShortcutOverride):
            self._set_input_mode(True)
        elif kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonDblClick):
            self._set_input_mode(False)
        return False

    def _set_input_mode(self, using_keyboard: bool):
        if self.using_keyboard != using_keyboard:
            self.using_keyboard = using_keyboard
            self._show_indicator(QW.QApplication.focusWidget(), using_keyboard)

    def _focus_changed(self, previous, current):
        self._show_indicator(previous, False)
        self._show_indicator(current, self.using_keyboard)

    def _show_indicator(self, widget: QW.QWidget | None, visible: bool):
        if not isinstance(widget, (QW.QAbstractButton, QW.QComboBox, QW.QListWidget)):
            return
        if not self.window.isAncestorOf(widget):
            return
        if bool(widget.property("keyboardFocus")) == visible:
            return

        widget.setProperty("keyboardFocus", visible)
        if isinstance(widget, QW.QListWidget):
            widget.viewport().update()
        else:
            style = widget.style()
            style.unpolish(widget)
            style.polish(widget)
            widget.update()
