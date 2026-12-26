from PyQt6.QtCore import QObject
from worker import DownloadWorker


class DownloadManager(QObject):
    def __init__(self):
        super().__init__()
        self.workers = []

    def create_download(self, url, folder, quality):
        if any((job.url, job.folder, job.quality) == (url, folder, quality)
               for job in self.workers):
            return None
        job = DownloadWorker(url, folder, quality)
        self.workers.append(job)
        job.stopped.connect(self.remove_worker)
        return job

    def remove_worker(self):
        job = self.sender()
        if job in self.workers:
            self.workers.remove(job)

    def cancel(self, worker):
        if worker in self.workers:
            worker.cancel()

    def cancel_all(self):
        for worker in self.workers[:]:
            worker.cancel()
