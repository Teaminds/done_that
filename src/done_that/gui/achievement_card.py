from PySide6 import QtGui as QG
from PySide6 import QtWidgets as QW
from PySide6.QtCore import QPointF, QRect, QSize, Qt

from .style import Theme


CARD_SIZE = QSize(224, 152)
STATUS_ROLE = Qt.ItemDataRole.UserRole + 1


class AchievementCardDelegate(QW.QStyledItemDelegate):
    def __init__(self, view: QW.QListView, theme: Theme):
        super().__init__(view)
        self.view = view
        self.theme = theme

    def sizeHint(self, option, index):
        if self.view.viewMode() == QW.QListView.ViewMode.IconMode:
            return CARD_SIZE
        return QSize(CARD_SIZE.width(), 68)

    def paint(self, painter, option, index):
        grid = self.view.viewMode() == QW.QListView.ViewMode.IconMode
        card = option.rect.adjusted(1, 1, -11 if grid else -2, -10 if grid else -7)
        content = card.adjusted(13, 11, -13, -11)
        keyboard_focus = bool(self.view.property("keyboardFocus"))
        selected = keyboard_focus and option.state & QW.QStyle.StateFlag.State_Selected
        focused = keyboard_focus and option.state & QW.QStyle.StateFlag.State_HasFocus
        hovered = option.state & QW.QStyle.StateFlag.State_MouseOver
        enabled = option.state & QW.QStyle.StateFlag.State_Enabled

        painter.save()
        painter.setRenderHint(QG.QPainter.RenderHint.Antialiasing)
        if not enabled:
            painter.setOpacity(0.65)
        theme = self.theme
        painter.setBrush(
            QG.QColor(theme.hover if selected or hovered else theme.surface)
        )
        painter.setPen(
            QG.QPen(
                QG.QColor(theme.accent if focused or selected else theme.border),
                2 if focused else 1,
            )
        )
        painter.drawRoundedRect(card, 11, 11)

        title_font = QG.QFont(option.font)
        title_font.setWeight(QG.QFont.Weight.DemiBold)
        title_metrics = QG.QFontMetrics(title_font)
        status_font = QG.QFont(option.font)
        status_font.setPointSize(9)
        status_metrics = QG.QFontMetrics(status_font)
        badge_height = status_metrics.height() + 6

        if grid:
            icon_rect = QRect(content.topLeft(), QSize(46, 46))
            title_rect = QRect(
                content.left(),
                icon_rect.bottom() + 7,
                content.width(),
                2 * title_metrics.lineSpacing(),
            )
            badge_y = content.bottom() - badge_height + 1
        else:
            icon_rect = QRect(content.left(), 0, 36, 36)
            icon_rect.moveCenter(content.center())
            icon_rect.moveLeft(content.left())
            title_x = icon_rect.right() + 13
            title_rect = QRect(
                title_x,
                content.top(),
                content.right() - title_x + 1,
                title_metrics.lineSpacing(),
            )
            badge_y = title_rect.bottom() + 3

        icon = index.data(Qt.ItemDataRole.DecorationRole)
        icon.paint(painter, icon_rect)
        painter.setFont(title_font)
        painter.setPen(QG.QColor(theme.text))
        self._draw_title(painter, title_rect, index.data(), title_metrics, grid)

        status = index.data(Qt.ItemDataRole.AccessibleDescriptionRole)
        background, foreground = theme.badges[index.data(STATUS_ROLE)]
        status = status_metrics.elidedText(
            status, Qt.TextElideMode.ElideRight, max(0, title_rect.width() - 14)
        )
        badge = QRect(
            title_rect.left(),
            badge_y,
            status_metrics.horizontalAdvance(status) + 14,
            badge_height,
        )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QG.QColor(background))
        painter.drawRoundedRect(badge, badge_height / 2, badge_height / 2)
        painter.setFont(status_font)
        painter.setPen(QG.QColor(foreground))
        painter.drawText(badge, Qt.AlignmentFlag.AlignCenter, status)
        painter.restore()

    @staticmethod
    def _draw_title(painter, rect, text, metrics, wrap):
        baseline = rect.top() + metrics.ascent()
        if wrap and metrics.horizontalAdvance(text) > rect.width():
            layout = QG.QTextLayout(text, painter.font())
            options = QG.QTextOption()
            options.setWrapMode(QG.QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
            layout.setTextOption(options)
            layout.beginLayout()
            line = layout.createLine()
            line.setLineWidth(rect.width())
            first_line_length = line.textLength()
            layout.endLayout()
            line.draw(painter, QPointF(rect.topLeft()))
            # QTextLayout returns offsets in UTF-16 code units.
            remaining = text.encode("utf-16-le")[2 * first_line_length :]
            text = remaining.decode("utf-16-le").lstrip()
            baseline += metrics.lineSpacing()
        elided = metrics.elidedText(text, Qt.TextElideMode.ElideRight, rect.width())
        painter.drawText(rect.left(), baseline, elided)
