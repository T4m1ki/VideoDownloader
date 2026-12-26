import os
import re
from pathlib import Path

from PyQt6.QtCore import QObject, QProcess, QTimer, pyqtSignal
from ytdlp_runner import launch


def format_selector(quality):
    if quality == "Только MP3":
        return "ba/b"
    limit = "" if quality == "Лучшее" else f"[height<={int(quality[:-1])}]"
    # Prefer AAC, then any audio. A single combined stream also works.
    return f"bv{limit}+ba[acodec^=mp4a]/bv{limit}+ba/b{limit}"


class DownloadWorker(QObject):
    finished = pyqtSignal()
    error = pyqtSignal(str)
    progress = pyqtSignal(int, str, str)
    stage = pyqtSignal(str)
    stalled = pyqtSignal()
    stopped = pyqtSignal()

    def __init__(self, url, folder, quality):
        super().__init__()
        self.url, self.folder, self.quality = url, folder, quality
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.readyReadStandardOutput.connect(self.read_output)
        self.process.finished.connect(self.process_finished)
        self.process.errorOccurred.connect(self.process_error)
        self.output_file = None
        self.user_cancelled = False
        self.pending = b""
        self.last_error = ""
        self.last_line = ""
        self.previous = None
        self.idle = QTimer(self)
        self.idle.setSingleShot(True)
        self.idle.setInterval(45000)
        self.idle.timeout.connect(self.stalled)
        self.processing = False
        self.last_bytes = None

    def start(self):
        audio = self.quality == "Только MP3"
        tag = "MP3" if audio else self.quality
        args = [
            "--newline", "--progress", "--no-overwrites", "--continue", "--part",
            "--socket-timeout", "15", "--retries", "3", "--fragment-retries", "3",
            "--abort-on-unavailable-fragments", "--no-quiet",
            "--progress-template", "postprocess:PROCESS|%(progress.status)s",
            "--progress-template", "download:DL|%(progress._percent_str)s|%(progress._speed_str)s|%(progress._eta_str)s|%(progress.downloaded_bytes)s",
            "--print", "after_move:FILE|%(filepath)s",
            "-P", self.folder, "-o", f"%(title).150s [{tag}] [%(id)s].%(ext)s",
            "-f", format_selector(self.quality),
        ]
        tools = Path(__file__).resolve().parent / "tools/ffmpeg/bin"
        if not (tools / "ffmpeg.exe").is_file():
            tools = Path(r"C:\ffmpeg\bin")
        if (tools / "ffmpeg.exe").is_file():
            args.extend(["--ffmpeg-location", str(tools)])
        if audio:
            args.extend(["-x", "--audio-format", "mp3", "--audio-quality", "0"])
        else:
            args.extend(["--merge-output-format", "mp4", "--remux-video", "mp4"])
        self.idle.start()
        launch(self.process, [*args, "--", self.url])

    def cancel(self):
        # Leave resumable partial files alone, including other jobs' files.
        self.idle.stop()
        self.user_cancelled = True
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill()

    def process_error(self, reason):
        if reason == QProcess.ProcessError.FailedToStart:
            self.idle.stop()
            self.stopped.emit()
            if not self.user_cancelled:
                self.error.emit(self.process.errorString())

    def read_output(self):
        self.feed(bytes(self.process.readAllStandardOutput()))

    def feed(self, data):
        lines = (self.pending + data).split(b"\n")
        self.pending = lines.pop()
        for raw in lines:
            line = raw.decode("utf-8", "replace").strip()
            if not line or self.user_cancelled:
                continue
            self.last_line = line[-300:]
            if line.startswith("FILE|"):
                self.output_file = line[5:]
            elif line.startswith("DL|"):
                fields = line.split("|")
                if len(fields) != 5:
                    continue
                _, percent, speed, eta, total = (field.strip() for field in fields)
                if self.last_bytes != total:
                    self.last_bytes = total
                    self.idle.start()
                    self.previous = None if self.processing else self.previous
                    self.processing = False
                match = re.search(r"[0-9]+", percent)
                value = min(99, int(match.group())) if match else 0
                update = (value, speed, eta)
                if update != self.previous:
                    self.progress.emit(*update)
                    self.previous = update
            elif "ERROR:" in line:
                self.last_error = line
            elif line.startswith(("PROCESS|", "[Merger]", "[ExtractAudio]", "[VideoRemuxer]")):
                self.processing = True
                self.idle.stop()
                self.stage.emit("Обработка файла…")
            elif "Retrying" in line and self.idle.isActive():
                self.stage.emit("Повторное подключение…")
                self.previous = None

    def process_finished(self, code, status):
        self.read_output()
        self.feed(b"\n")
        self.idle.stop()
        self.stopped.emit()
        if self.user_cancelled:
            return
        if code or status != QProcess.ExitStatus.NormalExit:
            self.error.emit(self.last_error or self.last_line or f"Код завершения {code}")
        elif self.output_file and os.path.isfile(self.output_file):
            self.finished.emit()
        else:
            self.error.emit("Не удалось найти сохранённый файл.")
