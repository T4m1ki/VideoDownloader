import json
import re
from PyQt6.QtCore import QObject, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtNetwork import QNetworkAccessManager, QNetworkRequest
from PyQt6.QtWidgets import QInputDialog, QMessageBox

VERSION = "1.0.1"
DEFAULT_REPO = ""


def repository(text):
    text = text.strip().rstrip("/").removesuffix(".git")
    match = re.fullmatch(r"(?:https://github\.com/)?([A-Za-z0-9-]+/[A-Za-z0-9_-][A-Za-z0-9_.-]*)", text)
    return match.group(1) if match else ""


def newer(tag):
    if not isinstance(tag, str) or not re.fullmatch(r"v?[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}", tag):
        return False
    return tuple(map(int, tag.lstrip("v").split("."))) > tuple(map(int, VERSION.split(".")))


class Updates(QObject):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.network = QNetworkAccessManager(self)
        self.pending = None
        self.repo = repository(window.settings.value("releaseRepo", DEFAULT_REPO))
        QTimer.singleShot(1400, self.check)

    def configure(self):
        text, ok = QInputDialog.getText(self.window, f"Обновления · {VERSION}",
            "Ссылка на публичный репозиторий GitHub\n"
            "Проверка при запуске. Пустая строка отключает её.", text=self.repo)
        if not ok:
            return
        repo = repository(text)
        if text.strip() and not repo:
            QMessageBox.warning(self.window, "Обновления", "Укажи адрес вида https://github.com/имя/проект")
            return
        self.repo = repo
        self.window.settings.setValue("releaseRepo", repo)
        if self.pending is not None:
            self.pending.abort()
        self.check(True)

    def check(self, manual=False):
        if not self.repo or self.pending is not None:
            return
        repo = self.repo
        req = QNetworkRequest(QUrl(f"https://api.github.com/repos/{repo}/releases/latest"))
        req.setRawHeader(b"User-Agent", b"VideoDownloader/1.0")
        req.setTransferTimeout(10000)
        reply = self.network.get(req)
        self.pending = reply
        reply.finished.connect(lambda: self.done(reply, repo, manual))

    def done(self, reply, repo, manual):
        if self.pending is reply:
            self.pending = None
        reply.deleteLater()
        if repo != self.repo:
            return
        try:
            tag = json.loads(bytes(reply.readAll()))["tag_name"]
        except (KeyError, TypeError, ValueError):
            if manual:
                QMessageBox.warning(self.window, "Обновления",
                    "Не удалось получить релиз. Проверь адрес, доступ к GitHub и наличие опубликованной версии.")
            return
        if not newer(tag):
            if manual:
                QMessageBox.information(self.window, "Обновления", f"Установлена версия {VERSION}. Более свежая версия не найдена.")
            return
        box = QMessageBox(self.window)
        box.setWindowTitle("Доступно обновление")
        box.setText(f"Video Downloader {tag} доступен на GitHub.\nУстановлена версия {VERSION}.")
        box.setInformativeText(f"{repo}\nСкачай MSI со страницы релиза и закрой программу перед установкой.")
        go = box.addButton("Открыть релиз", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Позже", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is go:
            QDesktopServices.openUrl(QUrl(f"https://github.com/{repo}/releases/tag/{tag}"))
