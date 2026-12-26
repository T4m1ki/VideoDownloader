from updates import Updates, VERSION
from icons import icon
from PyQt6.QtCore import QStandardPaths
import sys
import os


from popup_menu import PopupMenu

from styles import STYLE, appearance
from loading_overlay import Artwork, backdrop
from motion import draw_waves, TransferBar, FrameClock
from PyQt6.QtCore import QElapsedTimer
from PyQt6.QtCore import QTimer, QSize
from PyQt6.QtGui import QPainter, QPixmap, QImageReader

from download_card import DownloadCard

from download_manager import DownloadManager

from PyQt6.QtWidgets import (
    QApplication, QFileDialog, QMessageBox,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QLabel,
    QScrollArea,
    QFrame,
)

from PyQt6.QtCore import Qt, QUrl, QSettings


class MainWindow(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Video Downloader")       

        self.setWindowIcon(icon("app.ico"))
        self.resize(1060, 700)
        self.setMinimumSize(830, 470)
        self.settings = QSettings("Ivan", "VideoDownloader")
        default = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation) or os.path.expanduser("~")
        self.folder = self.settings.value("folder", default)
        if not os.path.isdir(self.folder):
            self.folder = default
        self.quality = "Лучшее"
        self.download_manager = DownloadManager()
        self.motion = self.settings.value("motionEnabled", True, type=bool)
        self.clock = QElapsedTimer()
        self.clock.start()
        self.frames = FrameClock(self)
        self.backdrop_key = None
        self.field = self.settings.value("design", "classic") == "endfield"
        self.photo = None
        self.load_photo(self.settings.value("wallpaper", ""))
        self.build_ui()
        self.popup = PopupMenu(self)
        self.installEventFilter(self)
        self.apply_design()
        self.splash = Artwork(self, "splash")
        self.splash.setGeometry(self.rect())
        self.splash.raise_()
        if self.motion:
            QTimer.singleShot(1050, self.splash.hide)
        else:
            self.splash.hide()

    def seconds(self):
        return self.clock.nsecsElapsed()/1e9 if self.motion else 0

    def tick(self):
        if self.isMinimized():
            return
        if self.splash.isVisible():
            self.splash.update()
            return
        if not self.photo:
            self.update(0,155,self.width(),self.height()-155)
            return
        else:
            for art in self.findChildren(Artwork):
                if art.isVisible() and art.mode in ("card","check"):
                    art.update()
        for bar in self.findChildren(TransferBar):
            if bar.isVisible() and bar.owner.state in ("downloading","restarting"):
                bar.update()

    def showEvent(self, event):
        super().showEvent(event)
        if self.motion:
            self.frames.start()

    def hideEvent(self, event):
        self.frames.stop()
        super().hideEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "splash"):
            self.splash.setGeometry(self.rect())

    def paintEvent(self, event):
        key = (self.size(), self.field, self.photo.cacheKey() if self.photo else 0, self.devicePixelRatioF())
        if self.backdrop_key != key:
            self.canvas = QPixmap(self.size() * self.devicePixelRatioF())
            self.canvas.setDevicePixelRatio(self.devicePixelRatioF())
            brush = QPainter(self.canvas)
            backdrop(brush, self.rect(), self.field, self.photo)
            brush.end()
            self.backdrop_key = key
        p = QPainter(self)
        p.drawPixmap(0, 0, self.canvas)
        if not self.photo:
            draw_waves(p,self.width(),self.height(),self.seconds(),self.field)
        p.end()

    def load_photo(self, path):
        if not path or not os.path.isfile(path):
            return False
        reader = QImageReader(path)
        reader.setAutoTransform(True)
        size = reader.size()
        if not size.isValid() or size.width()*size.height() > 64000000:
            return False
        if max(size.width(),size.height()) > 3000:
            reader.setScaledSize(size.scaled(QSize(3000,3000),Qt.AspectRatioMode.KeepAspectRatio))
        picture = reader.read()
        if picture.isNull():
            return False
        self.photo = QPixmap.fromImage(picture)
        return True

    def apply_design(self):
        QApplication.instance().setStyleSheet(appearance(self.field))
        self.design_btn.setText("Endfield  ▾" if self.field else "Оформление  ▾")
        if self.motion and self.isVisible():
            self.frames.start()
        else:
            self.frames.stop()
            self.frames.advance(finish=True)
        self.update()
        for art in self.findChildren(Artwork):
            art.update()

    def design_menu(self):
        items = [("classic", "Классическая"), ("endfield", "Endfield")]
        selected = "endfield" if self.field else "classic"
        actions = [(key, ("✓ " if key == selected else "") + text) for key,text in items]
        actions += [None, ("wallpaper", "Выбрать фон…")]
        if self.settings.value("wallpaper", ""):
            actions.append(("reset_photo", "Сбросить фон"))
        actions += [None, ("motion", ("✓ " if self.motion else "") + "Анимации")]
        btn = self.design_btn
        self.showPopup(actions, btn.mapTo(self,btn.rect().bottomLeft()), self.design_action, btn)

    def design_action(self, key):
        if key == "motion":
            self.motion = not self.motion
            self.settings.setValue("motionEnabled",self.motion)
        elif key == "wallpaper":
            path,_ = QFileDialog.getOpenFileName(self, "Фон окна", "",
                "Изображения (*.png *.jpg *.jpeg *.webp *.bmp)")
            if not path:
                return
            if not self.load_photo(path):
                QMessageBox.warning(self, "Фон", "Не удалось открыть изображение. Выберите файл до 64 Мп.")
                return
            self.settings.setValue("wallpaper", path)
        elif key == "reset_photo":
            self.photo = None
            self.settings.remove("wallpaper")
        else:
            self.field = key == "endfield"
            self.settings.setValue("design", key)
        self.apply_design()

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Папка для новых загрузок", self.folder)
        if folder:
            self.folder = folder
            self.settings.setValue("folder", folder)
            self.show_folder()

    def show_folder(self):
        name = os.path.basename(self.folder) or self.folder
        self.folder_btn.setText("Папка  ·  " + (name[:9] + "…" if len(name)>9 else name))
        self.folder_btn.setToolTip("Для новых загрузок: " + self.folder)

    def closeEvent(self, event):
        if self.download_manager.workers:
            answer = QMessageBox.question(self, "Закрыть приложение?",
                "Остановить активные загрузки и выйти?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
        self.download_manager.cancel_all()
        for card in self.findChildren(DownloadCard):
            card.worker.cancel()
        event.accept()

    def build_ui(self):

        main_layout = QVBoxLayout(self)

        main_layout.setContentsMargins(30, 24, 30, 16)
        main_layout.setSpacing(18)

        self.title = QLabel("Video Downloader")
        self.title.setObjectName("windowTitle")

        header = QHBoxLayout()
        logo = Artwork(self, "logo")
        logo.setObjectName("logo")
        logo.setFixedSize(38, 38)
        header.addWidget(logo)
        header.addSpacing(6)
        header.addWidget(self.title)
        header.addStretch()
        self.folder_btn = QPushButton()
        self.folder_btn.setMaximumWidth(174)
        self.folder_btn.clicked.connect(self.choose_folder)
        self.show_folder()
        self.updates = Updates(self)
        self.update_btn = QPushButton("Обновления")
        self.update_btn.setToolTip(f"Video Downloader {VERSION}")
        self.update_btn.clicked.connect(self.updates.configure)
        self.design_btn = QPushButton()
        self.design_btn.setObjectName("design")
        self.design_btn.setToolTip("Оформление и фон")
        self.design_btn.clicked.connect(self.design_menu)
        header.addWidget(self.design_btn)
        header.addWidget(self.update_btn)
        header.addWidget(self.folder_btn)
        main_layout.addLayout(header)

        # ---------- Верхняя панель ----------

        top_layout = QHBoxLayout()

        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(12)

        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("Ссылка на видео")

        top_layout.setSpacing(12)

        self.url_edit.setMinimumHeight(42)

        top_layout.addWidget(self.url_edit, 1)
        self.paste_btn = QPushButton("Вставить")
        self.add_btn = QPushButton("Добавить")
        self.add_btn.setObjectName("primary")
        for button in (self.paste_btn, self.add_btn):
            button.setMinimumHeight(42)
            top_layout.addWidget(button)
        self.paste_btn.clicked.connect(self.paste_url)
        self.add_btn.clicked.connect(self.add_card)
        self.hint = QLabel()
        self.hint.hide()
        self.url_edit.textChanged.connect(self.hint.hide)

        main_layout.addLayout(top_layout)
        main_layout.addWidget(self.hint)

        # ---------- Область карточек ----------

        bar = QHBoxLayout()
        heading = QLabel("Загрузки")
        heading.setObjectName("heading")
        bar.addWidget(heading)
        self.count = QLabel("0")
        self.count.setObjectName("count")
        bar.addWidget(self.count)
        bar.addStretch()
        main_layout.addLayout(bar)
        self.empty = Artwork(self, "empty")
        main_layout.addWidget(self.empty, 1)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)

        self.container = QWidget()
        self.container.setObjectName("listBody")
        self.scroll.viewport().setObjectName("listViewport")

        self.cards_layout = QVBoxLayout(self.container)
        self.cards_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.cards_layout.setSpacing(16)
        self.cards_layout.setContentsMargins(4, 2, 4, 12)

        self.scroll.setWidget(self.container)

        main_layout.addWidget(self.scroll, 1)
        self.scroll.hide()

        self.url_edit.returnPressed.connect(self.add_card)

    def paste_url(self):
        text = QApplication.clipboard().text().strip()
        if not text:
            self.hint.setText("Сначала скопируйте ссылку на видео.")
            self.hint.show()
            return
        self.url_edit.setText(text)
        self.url_edit.setFocus()

    def add_card(self):

        url = self.url_edit.text().strip()

        link = QUrl(url)
        if not link.isValid() or link.scheme() not in ("http", "https") or not link.host() or any(c.isspace() for c in url):
            self.hint.setText("Вставьте одну ссылку, начинающуюся с http:// или https://.")
            self.hint.show()
            return
        
        for existing in self.container.findChildren(DownloadCard):
            if existing.url == url and existing.folder == self.folder and existing.state == "loading":
                self.scroll.ensureWidgetVisible(existing)
                self.hint.setText("Ссылка уже есть в списке.")
                self.hint.show()
                return
        card = DownloadCard(url, self.folder, self.quality)

        card.worker.ready.connect(self.refresh_list)
        card.worker.error.connect(self.refresh_list)
        self.cards_layout.insertWidget(0, card)
        self.refresh_list()
        self.scroll.verticalScrollBar().setValue(0)
        self.url_edit.clear()
        self.url_edit.setFocus()

    def refresh_list(self):
        count = self.cards_layout.count()
        self.count.setText(str(count))
        checking = count == 1 and self.cards_layout.itemAt(0).widget().state == "loading"
        self.empty.checking(checking)
        self.empty.setVisible(count == 0 or checking)
        self.scroll.setVisible(count > 0 and not checking)

    def showPopup(self, actions, pos, callback, anchor=None):

        self.popup.hideAnimated()

        self.popup.open(
            actions,
            pos,
            callback,
            anchor
        )

    def eventFilter(self, obj, event):

        if self.popup.isVisible():

            from PyQt6.QtCore import QEvent

            if event.type() == QEvent.Type.KeyPress:

                if event.key() == Qt.Key.Key_Escape:

                    self.popup.hideAnimated()

                    return True

        return super().eventFilter(obj, event)


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())


