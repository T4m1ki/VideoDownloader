from PyQt6.QtCore import Qt, pyqtSignal, QRectF
from PyQt6.QtGui import QColor, QPainter, QPen, QFont
from PyQt6.QtWidgets import QPushButton


class PopupMenuItem(QPushButton):
    chosen = pyqtSignal(str)

    def __init__(self, key, text, parent=None):
        super().__init__(text.removeprefix("✓ "), parent)
        self.key = key
        self.selected = text.startswith("✓ ")
        self.setObjectName("popupItem")
        self.setProperty("tone", "danger" if key == "delete" else
                         "accent" if self.selected or key == "resume" else "normal")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setFixedHeight(38)
        font = self.font()
        font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
        self.setFont(font)
        self.clicked.connect(lambda: self.chosen.emit(key))

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(11, 9)
        p.setPen(QPen(self.palette().buttonText().color(), 1.6,
                      Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                      Qt.PenJoinStyle.RoundJoin))
        def lines(*pts):
            for a,b in zip(pts, pts[1:]):
                p.drawLine(*a,*b)
        if self.selected:
            lines((3,10),(8,15),(17,5))
        elif self.key == "wallpaper":
            p.drawRoundedRect(QRectF(2,3,16,14),2,2)
            p.drawEllipse(5,6,3,3)
            lines((3,15),(8,11),(10,13),(14,9),(18,13))
        elif self.key == "reset_photo":
            lines((2,9),(7,4),(7,14),(2,9))
            lines((6,9),(13,9),(16,12),(16,16))
        elif self.key == "open_folder":
            lines((2,16),(2,4),(8,4),(10,6),(18,6),(18,16),(2,16))
            p.drawLine(2,9,18,9)
        elif self.key == "open_file":
            p.drawRoundedRect(QRectF(3,2,14,16),2,2)
            lines((8,7),(13,10),(8,13),(8,7))
        elif self.key in ("resume","retry"):
            p.drawArc(3,3,14,14,120*16,300*16)
            lines((13,3),(17,4),(16,8))
        elif self.key == "cancel":
            p.drawEllipse(2,2,16,16)
            p.drawLine(8,7,8,13)
            p.drawLine(12,7,12,13)
        elif self.key == "delete":
            lines((4,6),(5,17),(15,17),(16,6))
            p.drawLine(2,5,18,5)
            p.drawLine(8,2,12,2)
            p.drawLine(8,8,8,14)
            p.drawLine(12,8,12,14)
        elif self.key == "copy":
            p.drawRoundedRect(QRectF(7,7,10,11),2,2)
            lines((4,13),(2,13),(2,2),(12,2),(12,4))
        else:
            p.drawEllipse(6,6,8,8)
        p.end()
