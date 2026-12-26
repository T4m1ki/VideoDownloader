from PyQt6.QtWidgets import QLabel
from PyQt6.QtGui import QPainter, QPainterPath, QPixmap
from PyQt6.QtCore import Qt, QRectF


class RoundedImageLabel(QLabel):

    def __init__(self, radius=10):
        super().__init__()

        self.radius = radius
        self.pix = None

        self.setMinimumSize(200, 112)

    def setPixmap(self, pixmap):

        self.pix = pixmap

        self.update()

    def paintEvent(self, event):

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()), self.radius, self.radius)

        painter.setClipPath(path)

        if self.pix:

            scaled = self.pix.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation
            )

            x = (scaled.width() - self.width()) // 2
            y = (scaled.height() - self.height()) // 2

            painter.drawPixmap(
                0,
                0,
                scaled,
                x,
                y,
                self.width(),
                self.height()
            )

        else:

            painter.fillRect(self.rect(), Qt.GlobalColor.transparent)