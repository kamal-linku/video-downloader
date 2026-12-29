# Video downloader for sites supported by yt-dlp (not all sites or DRM).
# Setup: py -m pip install -U yt-dlp
# Optional: add FFmpeg to PATH for best video and audio quality.
# Run: py downloader.py  |  Videos are saved in the downloads folder here.
# Download only videos you have permission to save.

from pathlib import Path
from urllib.parse import urlparse
import shutil
import sys

try:
    import yt_dlp
except ImportError:
    sys.exit("Install yt-dlp first: py -m pip install -U yt-dlp")

url = input("Paste a video URL: ").strip()
parsed = urlparse(url)
if parsed.scheme not in ("http", "https") or not parsed.netloc:
    sys.exit("Please enter a valid HTTP or HTTPS URL.")

folder = Path(__file__).resolve().parent / "downloads"
folder.mkdir(exist_ok=True)
has_ffmpeg = shutil.which("ffmpeg") is not None
if not has_ffmpeg:
    print("FFmpeg not found; using a combined video and audio format.")

options = {}
options["outtmpl"] = str(folder / "%(title).180B [%(id)s].%(ext)s")
options["windowsfilenames"] = True
options["noplaylist"] = True
options["format"] = "bestvideo+bestaudio/best" if has_ffmpeg else "best"

try:
    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([url])
    print(f"Saved in: {folder}")
except yt_dlp.utils.DownloadError as exc:
    sys.exit(f"Download failed: {exc}")

