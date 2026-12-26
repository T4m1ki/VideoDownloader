import json
from ytdlp_runner import launch
from PyQt6.QtCore import QObject, QProcess, QTimer, pyqtSignal


class InfoWorker(QObject):
    ready = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, url, parent=None):
        super().__init__(parent)
        self.url = url
        self.active = False
        self.process = QProcess(self)
        self.process.finished.connect(self.complete)
        self.process.errorOccurred.connect(self.failed)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.timeout)

    def start(self):
        self.active = True
        self.timer.start(45000)
        launch(self.process, [
            "--dump-single-json", "--socket-timeout", "10",
            "--retries", "1", "--extractor-retries", "1", "--", self.url
        ])

    def cancel(self):
        self.active = False
        self.timer.stop()
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill()

    def timeout(self):
        self.cancel()
        self.error.emit("Нет ответа за 45 секунд. Проверьте соединение и повторите.")

    def failed(self, reason):
        if self.active and reason == QProcess.ProcessError.FailedToStart:
            self.cancel()
            self.error.emit(self.process.errorString())

    def complete(self, code, status):
        if not self.active:
            return
        self.active = False
        self.timer.stop()
        if code or status != QProcess.ExitStatus.NormalExit:
            log = bytes(self.process.readAllStandardError()).decode("utf8", "replace").strip()
            self.error.emit(log.splitlines()[-1] if log else "Ошибка yt-dlp")
            return
        try:
            data = json.loads(bytes(self.process.readAllStandardOutput()))
        except ValueError:
            data = None
        if not isinstance(data, dict) or not data.get("formats"):
            self.error.emit("Нет доступных форматов. Проверьте ссылку на видео.")
            return
        self.ready.emit(data)
