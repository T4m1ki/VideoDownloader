import os
from PyQt6.QtNetwork import QNetworkAccessManager, QNetworkRequest

from icons import icon
from loading_overlay import LoadingOverlay
from motion import TransferBar

from PyQt6.QtGui import (
    QColor,
    QPixmap,
    QDesktopServices
    )

from PyQt6.QtCore import (
    Qt,
    QUrl,
    QSize,
    QPropertyAnimation,
    QVariantAnimation,
    QEasingCurve,
    QPoint,
    QParallelAnimationGroup,
    )

from PyQt6.QtWidgets import (
    QApplication,
    QGraphicsOpacityEffect,
    QWidget,
    QLabel,
    QPushButton,
    QProgressBar,
    QHBoxLayout,
    QMessageBox,
    QVBoxLayout,
    QGraphicsDropShadowEffect
    )

from popup_menu import PopupMenu
from rounded_label import RoundedImageLabel
from info_worker import InfoWorker


class DownloadCard(QWidget):

    def __init__(self, url, folder, quality):
        super().__init__()

        from PyQt6.QtCore import (
            QPropertyAnimation,
            QEasingCurve,
            QPoint,
        )

        self.setObjectName("cardShell")
        self.url = url
        self.folder = folder
        self.quality = quality

        self.worker = None
        self.download_worker = None

        self.state = "loading"

        self.loading = None
        self.build_ui()

        self.loading = LoadingOverlay(self.card)

        self.loading.resize(self.size())
        self.loading.show()

        self.load_info()

    # ==========================================================
    # Получение информации о видео
    # ==========================================================

    def load_info(self):

        self.speed_label.setText("Получение информации...")
        self.eta_label.setText("")

        self.state = "loading"
        self.progress.setFormat("%p%")
        self.download_btn.setEnabled(False)
        self.quality_btn.setEnabled(False)
        self.author.setText("")
        self.author.setToolTip("")
        self.title.setText("Получение информации…")
        if self.worker is not None:
            self.worker.deleteLater()
        self.worker = InfoWorker(self.url, self)

        self.worker.ready.connect(self.info_loaded)
        self.worker.error.connect(self.info_error)

        self.worker.start()

    # ==========================================================
    # Информация получена
    # ==========================================================

    def info_loaded(self, info):

        self.video_info = info

        self.title.setText(info.get("title", "-"))
        self.title.setToolTip(self.title.text())

        self.author.setText(info.get("uploader") or "—")

        seconds = int(info.get("duration") or 0)

        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60

        if hours > 0:
            self.duration.setText(f"{hours}:{minutes:02}:{secs:02}")
        else:
            self.duration.setText(f"{minutes}:{secs:02}")

        self.state = "ready"
        self.download_btn.setText("Скачать")
        self.speed_label.setText("Готово к загрузке")
        if not any(f.get("vcodec") not in (None, "none") for f in info["formats"]):
            self.quality = "Только MP3"
        self.quality_selected(self.quality)
        self.download_btn.setEnabled(True)
        self.quality_btn.setEnabled(True)
        self.hide_loading()
        url = QUrl(info.get("thumbnail") or "")
        if url.scheme() in ("http", "https"):
            self.network = QNetworkAccessManager(self)
            request = QNetworkRequest(url)
            request.setTransferTimeout(8000)
            self.network.finished.connect(self.show_thumbnail)
            self.network.get(request)

    def show_thumbnail(self, reply):
        pix = QPixmap()
        if pix.loadFromData(reply.readAll()):
            self.thumbnail.setPixmap(pix.scaled(
                self.thumbnail.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation))
        reply.deleteLater()

    def info_error(self, text):

        self.hide_loading()

        self.state = "error"

        self.title.setText("Не удалось получить информацию")
        self.author.setTextFormat(Qt.TextFormat.PlainText)
        self.author.setText(text[:65] + ("…" if len(text) > 65 else ""))
        self.author.setToolTip(text)
        self.duration.setText("--:--")

        self.speed_label.setText("❌ Ошибка")
        self.eta_label.setText("")

        self.download_btn.setEnabled(False)
        self.quality_btn.setEnabled(False)



    # ==========================================================
    # Запуск загрузки
    # ==========================================================

    def available_qualities(self):

        if not hasattr(self, "video_info"):
            return ["Лучшее", "Только MP3"]

        available = {
            fmt.get("height")
            for fmt in self.video_info.get("formats", [])
            if fmt.get("height")
        }

        qualities = ["Лучшее"]

        for h in (2160, 1440, 1080, 720, 480):

            if h in available:
                qualities.append(f"{h}p")

        qualities.append("Только MP3")

        return qualities

    def show_quality_menu(self):

        qualities = self.available_qualities()

        actions = []

        actions.append(("Лучшее", self.decorate_quality("Лучшее")))

        if len(qualities) > 2:
            actions.append(None)

        for quality in qualities[1:-1]:
            actions.append(
                (quality, self.decorate_quality(quality))
            )

        actions.append(None)

        actions.append(
            ("Только MP3",
             self.decorate_quality("Только MP3"))
        )

        window = self.window()

        pos = self.quality_btn.mapTo(
            window,
            self.quality_btn.rect().bottomLeft()
        )

        popup = window.popup
        popup.adjustSize()

        pos.setY(pos.y() + 4)

        window.showPopup(
            actions,
            pos,
            self.quality_selected,
            self.quality_btn
        )

    def decorate_quality(self, quality):

        if quality == self.quality:
            return f"✓ {quality}"

        return quality

    def existing_file(self):
        audio = self.quality == "Только MP3"
        tag = "MP3" if audio else self.quality
        extension = ".mp3" if audio else ".mp4"
        video_id = self.video_info.get("id")
        suffix = f" [{tag}] [{video_id}]" if video_id else None
        # Older downloads did not include the ID. Require an exact title.
        title = self.video_info.get("title")
        legacy = f"{title} [{tag}]" if title else None
        fallback = None
        try:
            with os.scandir(self.folder) as files:
                for entry in files:
                    stem, ext = os.path.splitext(entry.name)
                    if ext.lower() != extension:
                        continue
                    exact = suffix and stem.endswith(suffix)
                    if not exact and stem != legacy:
                        continue
                    try:
                        if not entry.is_file() or not entry.stat().st_size:
                            continue
                    except OSError:
                        continue
                    if exact:
                        return entry.path
                    fallback = entry.path
        except OSError:
            return None
        return fallback

    def show_saved(self, path):
        self.output_file = path
        self.state = "finished"
        self.progress.setFormat("%p%")
        self.progress.setValue(100)
        self.download_btn.setText("Открыть")
        self.download_btn.setEnabled(True)
        self.quality_btn.setEnabled(True)
        self.speed_label.setText("Файл уже скачан")
        self.speed_label.setToolTip(path)
        self.eta_label.clear()

    def quality_selected(self, quality):
        if self.state not in ("ready", "cancelled", "failed", "finished"):
            return
        keep_error = self.state == "failed" and self.quality == quality
        self.quality = quality
        self.quality_btn.setText(f"{quality} ▼")
        path = self.existing_file()
        if path:
            self.show_saved(path)
        elif not keep_error:
            self.output_file = None
            self.state = "ready"
            self.progress.setValue(0)
            self.progress.setFormat("%p%")
            self.speed_label.setText("Готово к загрузке")
            self.download_btn.setText("Скачать")
            self.speed_label.setToolTip("")
            self.eta_label.clear()

    def stalled(self):
        if self.state != "downloading":
            return
        self.state = "stalled"
        self.progress.update()
        self.download_btn.setText("Перезапустить")
        self.show_stage("Нет новых данных 45 секунд")

    def restart_stalled(self):
        self.state = "restarting"
        self.show_stage("Переподключение…")
        self.download_btn.setEnabled(False)
        self.download_worker.stopped.connect(self.restart_after_stop)
        self.download_worker.cancel()

    def restart_after_stop(self):
        if self.state == "restarting":
            self.state = "cancelled"
            self.start_download()

    def start_download(self):
        if self.state == "stalled":
            self.restart_stalled()
            return
        if self.state == "restarting":
            return
        resuming = self.state in ("cancelled", "failed")
        if self.state == "finished":
            self.open_file()
            return
        if self.state == "downloading":
            self.cancel_download()
            return
        path = self.existing_file()
        if path:
            self.show_saved(path)
            return
        self.state = "downloading"
        self.progress.update()
        self.download_btn.setText("Отменить")
        self.speed_label.setToolTip("")

        self.download_btn.setEnabled(True)
        self.quality_btn.setEnabled(False)

        self.speed_label.setText("Подготовка...")
        self.eta_label.setText("")

        self.progress.setFormat("%p%")
        if not resuming:
            self.progress.setValue(0)
        self.download_worker = self.window().download_manager.create_download(
            self.url, self.folder, self.quality)
        if self.download_worker is None:
            self.download_error("Загрузка уже выполняется")
            return
        self.download_worker.stalled.connect(self.stalled)
        self.download_worker.stage.connect(self.show_stage)
        self.download_worker.progress.connect(self.update_progress)
        self.download_worker.finished.connect(self.download_finished)
        self.download_worker.error.connect(self.download_error)

        self.download_worker.start()

    # ==========================================================
    # Обновление прогресса
    # ==========================================================

    def update_progress(self, percent, speed, eta):

        if self.state == "stalled":
            self.state = "downloading"
            self.download_btn.setText("Отменить")
        if self.state != "downloading":
            return
        self.progress.setValue(percent)
        self.speed_label.setText(f"Скорость   {speed}")
        self.eta_label.setText(f"Осталось   {eta}")

    def show_stage(self, text):
        if self.state == "stalled" and self.download_worker.processing:
            self.state = "downloading"
            self.download_btn.setText("Отменить")
        self.speed_label.setText(text)
        self.eta_label.clear()

    def download_finished(self):
        self.show_saved(self.download_worker.output_file)
        self.speed_label.setText("Готово")

    def download_error(self, text):
        self.state = "failed"
        self.progress.update()
        self.download_btn.setText("Возобновить")

        self.download_btn.setEnabled(True)
        self.quality_btn.setEnabled(True)

        self.eta_label.clear()
        self.speed_label.setText("HTTP 403 — доступ запрещён" if "403" in text else text[:60])
        self.speed_label.setToolTip(text)
        print(text)


    def build_ui(self):

        # ==========================================================
        # Миниатюра
        # ==========================================================

        self.thumbnail = RoundedImageLabel(radius=10)
        self.thumbnail.setObjectName("thumbnail")
        self.thumbnail.setFixedSize(172, 98)

        # ==========================================================
        # Название
        # ==========================================================

        self.title = QLabel("Получение информации...")
        self.title.setObjectName("title")
        self.title.setTextFormat(Qt.TextFormat.PlainText)
        self.title.setWordWrap(True)

        # ==========================================================
        # Автор
        # ==========================================================

        self.author = QLabel("-")
        self.author.setTextFormat(Qt.TextFormat.PlainText)
        self.author.setObjectName("author")

        # ==========================================================
        # Длительность
        # ==========================================================

        self.duration = QLabel("--:--")
        self.duration.setObjectName("duration")

        # ==========================================================
        # Статус
        # ==========================================================

        self.speed_label = QLabel("⚡ Скорость: —")
        self.speed_label.setTextFormat(Qt.TextFormat.PlainText)
        self.speed_label.setObjectName("status")

        self.eta_label = QLabel("⏳ Осталось: —")
        self.eta_label.setObjectName("status")

        # ==========================================================
        # ProgressBar
        # ==========================================================

        self.progress = TransferBar(self)
        self.progress.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(True)
        self.progress.setFormat("%p%")

        # Анимация ProgressBar
        self.menu_btn = QPushButton()

        self.menu_btn.setIcon(
            icon("more_vert.svg")
        )
        self.menu_btn.setObjectName("menuButton")
        self.menu_btn.setFixedSize(36, 36)

        self.menu_btn.setIconSize(
            QSize(18, 18)
        )

        self.menu_btn.clicked.connect(self.show_menu)

        self.quality_btn = QPushButton("Лучшее ▼")
        self.quality_btn.setFixedHeight(36)
        self.quality_btn.setMinimumWidth(110)

        self.quality_btn.clicked.connect(self.show_quality_menu)

        self.download_btn = QPushButton("Скачать")
        self.download_btn.setObjectName("primary")
        self.download_btn.setFixedSize(132, 36)
        self.download_btn.clicked.connect(self.start_download)

        # ==========================================================
        # Верхняя строка
        # ==========================================================

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)

        header.addStretch()

        header.addWidget(self.quality_btn)
        header.addSpacing(4)

        header.addWidget(self.download_btn)
        header.addSpacing(4)

        header.addWidget(self.menu_btn)

        # ==========================================================
        # Автор • Длительность
        # ==========================================================

        info = QHBoxLayout()
        info.setContentsMargins(0, 0, 0, 0)
        info.setSpacing(6)

        info.addWidget(self.author)

        dot = QLabel("•")
        dot.setObjectName("separator")

        info.addWidget(dot)
        info.addWidget(self.duration)

        info.addStretch()

        # ==========================================================
        # Правая колонка
        # ==========================================================

        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(4)

        right.addWidget(self.title)
        info.addLayout(header)
        right.addLayout(info)
        right.addSpacing(2)
        right.addWidget(self.progress)
        status = QHBoxLayout()
        status.addWidget(self.speed_label)
        status.addStretch()
        status.addWidget(self.eta_label)
        right.addLayout(status)

        # ==========================================================
        # Основная строка
        # ==========================================================

        content = QHBoxLayout()
        content.setContentsMargins(0, 0, 0, 0)
        content.setSpacing(12)

        content.addWidget(self.thumbnail)
        content.addLayout(right, 1)

        # ==========================================================
        # Внутренняя карточка
        # ==========================================================

        self.card = QWidget()
        
        self.card.setObjectName("downloadCard")

        self.card.setMouseTracking(True)
        self.setMouseTracking(True)

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(0)

        card_layout.addLayout(content)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 3, 2, 3)
        layout.addWidget(self.card)
        self.arrival = None

    def playAppearAnimation(self):
        if not getattr(self.window(), "motion", True):
            return
        if self.arrival:
            self.arrival.stop()
            self.arrival.deleteLater()
        effect = QGraphicsOpacityEffect(self.card)
        self.card.setGraphicsEffect(effect)
        self.arrival = QVariantAnimation(self)
        self.arrival.setStartValue(0.0)
        self.arrival.setEndValue(1.0)
        self.arrival.setDuration(440)
        self.arrival.setEasingCurve(QEasingCurve.Type.OutCubic)

        def step(amount):
            effect.setOpacity(amount)
            self.layout().setContentsMargins(2+round(38*(1-amount)),3,2,3)

        def finish():
            self.layout().setContentsMargins(2,3,2,3)
            self.card.setGraphicsEffect(None)

        self.arrival.valueChanged.connect(step)
        self.arrival.finished.connect(finish)
        step(0)
        self.window().frames.play(self.arrival)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if self.loading is not None:
            self.loading.resize(self.card.size())

    def hide_loading(self):
        if self.loading:
            self.loading.hide()
            self.loading.deleteLater()
            self.loading = None
        self.playAppearAnimation()

    def show_menu(self):

        window = self.window()
        menu = window.popup

        if menu.isVisible():

            if menu.anchor is self.menu_btn:
                menu.hideAnimated()
                return

            menu.hide()
        
        
        actions = []
        if self.state == "finished":
            actions.append(("open_file", "Открыть файл"))
        if self.state == "failed":
            actions.append(("resume", "Возобновить"))
        elif self.state == "stalled":
            actions.append(("resume", "Перезапустить"))
        elif self.state == "cancelled" and hasattr(self, "video_info"):
            actions.append(("resume", "Скачать"))
        elif self.state in ("error", "cancelled"):
            actions.append(("retry", "Повторить запрос"))
        actions.extend([("open_folder", "Открыть папку"), ("copy", "Копировать ссылку")])
        if self.state in ("loading", "downloading", "stalled"):
            actions.append(("cancel", "Остановить"))
        actions.extend([None, ("delete", "Убрать из списка")])

        window = self.window()

        menu = window.popup

        pos = self.menu_btn.mapTo(
            window,
            self.menu_btn.rect().bottomLeft()
        )

        popup = window.popup

        popup.adjustSize()

        pos.setX(
            pos.x() - popup.width() + self.menu_btn.width()
        )

        pos.setY(pos.y() + 4)

        window.showPopup(
            actions,
            pos,
            self.menu_action,
            self.menu_btn
        )

    def menu_action(self, action):

        if action == "copy":
            QApplication.clipboard().setText(self.url)
        elif action == "resume" and self.state in ("stalled", "failed", "cancelled"):
            self.start_download()
        elif action == "delete":
            self.delete_card()

        elif action == "cancel":
            self.cancel_download()

        elif action == "open_folder":
            self.open_folder()

        elif action == "retry":
            self.retry_download()

        elif action == "open_file":
            self.open_file()

    def cancel_download(self):
        if self.state == "loading":
            self.worker.cancel()
            self.hide_loading()
            self.title.setText("Получение информации отменено")
        
        if self.download_worker:
            self.window().download_manager.cancel(
                self.download_worker
            )

        self.state = "cancelled"
        self.progress.update()
        if hasattr(self, "video_info"):
            self.download_btn.setText("Скачать")
            self.download_btn.setEnabled(True)
            self.quality_btn.setEnabled(True)

        self.speed_label.setText("Загрузка остановлена")
        self.eta_label.setText("")
        self.progress.setFormat("%p%")


    def delete_card(self):

        self.cancel_download()

        window = self.window()
        window.cards_layout.removeWidget(self)
        self.setParent(None)
        window.refresh_list()
        self.deleteLater()


    def open_folder(self):

        if os.path.exists(self.folder):
            QDesktopServices.openUrl(
                QUrl.fromLocalFile(self.folder)
            )


    def retry_download(self):

        if self.state in ("error", "cancelled") and not hasattr(self, "video_info"):
            self.load_info()
        elif self.state in ("finished", "cancelled") and hasattr(self, "video_info"):
            self.state = "ready"
            self.start_download()


    def open_file(self):
        if self.state != "finished":
            return
        if not self.output_file or not os.path.isfile(self.output_file):
            self.quality_selected(self.quality)
            if not self.output_file:
                self.speed_label.setText("Файл перемещён или удалён")
                return
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(self.output_file)):
            self.speed_label.setText("Не удалось открыть файл")
