import os
import shutil
import sys
from pathlib import Path
from PyQt6.QtCore import QProcessEnvironment


def launch(process, args):
    env = QProcessEnvironment.systemEnvironment()
    deps = Path(__file__).resolve().parent / "downloader_lib"
    if deps.is_dir():
        env.insert("PYTHONPATH", str(deps))
    process.setProcessEnvironment(env)
    vs = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Microsoft Visual Studio"
    nodes = sorted(vs.glob("*/*/MSBuild/Microsoft/VisualStudio/NodeJs/node.exe"), reverse=True)
    node = str(nodes[0]) if nodes else shutil.which("node")
    bundled = deps.parent / "tools/node/node.exe"
    if bundled.is_file():
        node = str(bundled)
        env.insert("PATH", str(deps.parent / "tools/ffmpeg/bin") + os.pathsep + env.value("PATH"))
        process.setProcessEnvironment(env)
    options = ["--ignore-config", "--no-playlist", "--encoding", "utf-8"]
    if node:
        options.extend(["--js-runtimes", "node:" + node])
    from importlib.metadata import distributions
    version = next((d.version for d in distributions(path=[str(deps)])
                    if d.metadata["Name"].lower().replace("_", "-") == "yt-dlp"), "unknown")
    print(f"[Downloader] yt-dlp {version} | JS: {node}", flush=True)
    python = deps.parent / "python.exe"
    process.start(str(python) if bundled.is_file() and python.is_file() else sys.executable, ["-X", "utf8", "-m", "yt_dlp", *options, *args])
