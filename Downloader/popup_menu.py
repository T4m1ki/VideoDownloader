from PyQt6.QtCore import (
    Qt,
    QPoint,
    pyqtSignal,
    QPropertyAnimation,
    QEasingCurve,
)

from popup_item import PopupMenuItem

from PyQt6.QtGui import QColor

from PyQt6.QtWidgets import (
    QFrame,
    QPushButton,
    QVBoxLayout,
    QGraphicsDropShadowEffect,
)


class PopupMenu(QFrame):

    actionTriggered = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)

        self.setObjectName("popupMenu")

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(0, 0, 0, 140))
        #self.setGraphicsEffect(shadow)

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(6, 6, 6, 6)
        self.layout.setSpacing(4)

        self.hide()
        self.anchor = None

        self.anim = QPropertyAnimation(self, b"pos")
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        self.anchor = None

    # --------------------------------------------------------

    def clear(self):

        while self.layout.count():

            item = self.layout.takeAt(0)

            widget = item.widget()

            if widget:
                widget.hide()
                widget.deleteLater()

    # --------------------------------------------------------

    def setActions(self, actions):

        self.clear()
        self.setFixedWidth(226 if any(a and a[0] in ("delete","wallpaper") for a in actions) else 166)

        for action in actions:

            if action is None:

                line = QFrame()
                line.setObjectName("popupSeparator")
                line.setFixedHeight(1)

                self.layout.addWidget(line)

                continue

            key, text = action

            item = PopupMenuItem(
                key,
                text
            )

            item.chosen.connect(
                self.clicked
            )

            self.layout.addWidget(item)

        self.adjustSize()

    # --------------------------------------------------------

    def clicked(self, key):

        self.hide()
        self.actionTriggered.emit(key)

    # --------------------------------------------------------

    def showAnimated(self, pos):

        if self.anim.state() != QPropertyAnimation.State.Stopped:
            self.anim.stop()

        self.adjustSize()

        parent = self.parentWidget()

        x = pos.x()
        y = pos.y() + 8

        if parent:

            margin = 8

            if x + self.width() > parent.width() - margin:
                x = parent.width() - self.width() - margin

            if y + self.height() > parent.height() - margin:
                y = pos.y() - self.height() - 12 - (self.anchor.height() if self.anchor else 0)

            x = max(margin, x)
            y = max(margin, y)

        self.move(x, y - 6)

        self.show()
        self.raise_()
        self.setFocus()

        try:
            self.anim.finished.disconnect()
        except TypeError:
            pass

        self.anim.setDuration(130)
        self.anim.setStartValue(QPoint(x, y - 6))
        self.anim.setEndValue(QPoint(x, y))

        self.window().frames.play(self.anim)

    def hideAnimated(self):

        if not self.isVisible():
            return

        if self.anim.state() != QPropertyAnimation.State.Stopped:
            self.anim.stop()

        try:
            self.anim.finished.disconnect()
        except TypeError:
            pass

        self.anim.setDuration(120)
        self.anim.setStartValue(self.pos())
        self.anim.setEndValue(
            QPoint(
                self.x(),
                self.y() - 6
            )
        )

        self.anim.finished.connect(self.hide)

        self.window().frames.play(self.anim)
     
    def open(self, actions, pos, callback, anchor=None):

        self.anchor = anchor

        try:
            self.actionTriggered.disconnect()
        except TypeError:
            pass

        self.actionTriggered.connect(callback)

        self.setActions(actions)

        if anchor is not None:
            pos.setX(anchor.mapTo(self.parentWidget(), QPoint(anchor.width(), 0)).x()-self.width())
        self.showAnimated(pos)

    def closeMenu(self):

        self.hideAnimated()

    def keyPressEvent(self, event):

        if event.key() == Qt.Key.Key_Escape:

            self.closeMenu()
            return

        super().keyPressEvent(event)

    def focusOutEvent(self, event):

        self.closeMenu()

        super().focusOutEvent(event)