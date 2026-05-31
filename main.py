import sys
import os
import time
import threading
import datetime
import subprocess
import urllib.request
import zipfile
import shutil
from pathlib import Path

from PIL import ImageGrab
import pystray
from pystray import MenuItem as Item
from PIL import Image, ImageDraw
import schedule


INTERVAL_OPTIONS = [1, 2, 5, 10, 15, 30]
INTERVAL_MINUTES = 5
SCREENSHOTS_DIR = Path.home() / "workday-timelapse" / "screenshots"
OUTPUT_DIR = Path.home() / "workday-timelapse" / "timelapses"
FFMPEG_DIR = Path.home() / "workday-timelapse" / "ffmpeg"
FFMPEG_EXE = FFMPEG_DIR / "ffmpeg.exe"

FFMPEG_URL = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"

_recording = False
_icon = None
_session_date = None


def get_ffmpeg_path() -> str:
    """Return ffmpeg path — system one if available, else local downloaded copy."""
    if shutil.which("ffmpeg"):
        return "ffmpeg"
    if FFMPEG_EXE.exists():
        return str(FFMPEG_EXE)
    return None


def download_ffmpeg():
    """Download ffmpeg from GitHub releases and extract the exe."""
    FFMPEG_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = FFMPEG_DIR / "ffmpeg.zip"

    print("Downloading ffmpeg...")
    urllib.request.urlretrieve(FFMPEG_URL, zip_path)

    print("Extracting...")
    with zipfile.ZipFile(zip_path, "r") as zf:
        # find ffmpeg.exe inside the archive
        for name in zf.namelist():
            if name.endswith("bin/ffmpeg.exe"):
                with zf.open(name) as src, open(FFMPEG_EXE, "wb") as dst:
                    dst.write(src.read())
                break

    zip_path.unlink(missing_ok=True)
    print(f"ffmpeg ready at {FFMPEG_EXE}")


def ensure_ffmpeg():
    """Check for ffmpeg, download if missing. Runs in background thread."""
    if get_ffmpeg_path():
        return
    print("ffmpeg not found, downloading automatically...")
    try:
        download_ffmpeg()
    except Exception as e:
        print(f"Failed to download ffmpeg: {e}")


def ensure_dirs():
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=ensure_ffmpeg, daemon=True).start()


def take_screenshot():
    if not _recording:
        return
    ts = datetime.datetime.now().strftime("%H-%M-%S")
    folder = SCREENSHOTS_DIR / _session_date
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{ts}.png"
    img = ImageGrab.grab()
    img = img.resize((1280, 720), Image.LANCZOS)
    img.save(path, optimize=True)


def set_interval(minutes: int):
    global INTERVAL_MINUTES
    INTERVAL_MINUTES = minutes
    schedule.clear()
    schedule.every(INTERVAL_MINUTES).minutes.do(take_screenshot)
    update_icon()
    print(f"Interval set to {minutes} min")


def screenshot_loop():
    schedule.every(INTERVAL_MINUTES).minutes.do(take_screenshot)
    while True:
        schedule.run_pending()
        time.sleep(10)


def start_recording():
    global _recording, _session_date
    if _recording:
        return
    _recording = True
    _session_date = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M")
    take_screenshot()  # immediate first shot
    update_icon()
    print(f"Recording started: {_session_date}")


def stop_and_compile():
    global _recording
    if not _recording:
        return
    _recording = False
    update_icon()
    date = _session_date
    print(f"Compiling timelapse for {date}...")
    threading.Thread(target=compile_timelapse, args=(date,), daemon=True).start()


def compile_timelapse(date):
    folder = SCREENSHOTS_DIR / date
    frames = sorted(folder.glob("*.png"))
    if not frames:
        print("No frames found.")
        return

    output_path = OUTPUT_DIR / f"{date}.mp4"

    # Write frame list for ffmpeg
    list_file = folder / "frames.txt"
    with open(list_file, "w") as f:
        for frame in frames:
            f.write(f"file '{frame.as_posix()}'\n")
            f.write("duration 0.15\n")

    ffmpeg = get_ffmpeg_path()
    if not ffmpeg:
        print("ffmpeg not available yet, still downloading...")
        return

    cmd = [
        ffmpeg, "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(list_file),
        "-vf", "fps=10,format=yuv420p",
        "-movflags", "+faststart",
        str(output_path)
    ]

    try:
        subprocess.run(cmd, check=True, capture_output=True)
        print(f"Timelapse saved: {output_path}")
        os.startfile(str(OUTPUT_DIR))
    except FileNotFoundError:
        print("ffmpeg not found. It will be downloaded automatically on next launch.")
    except subprocess.CalledProcessError as e:
        print(f"ffmpeg error: {e.stderr.decode()}")


def open_screenshots():
    if _session_date:
        folder = SCREENSHOTS_DIR / _session_date
        folder.mkdir(parents=True, exist_ok=True)
        os.startfile(str(folder))
    else:
        os.startfile(str(SCREENSHOTS_DIR))


def open_timelapses():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    os.startfile(str(OUTPUT_DIR))


def make_icon_image(recording: bool) -> Image.Image:
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    color = (220, 50, 50) if recording else (80, 80, 80)
    draw.ellipse([4, 4, 60, 60], fill=color)
    if recording:
        # pulsing dot indicator — white center
        draw.ellipse([22, 22, 42, 42], fill=(255, 255, 255))
    return img


def update_icon():
    if _icon:
        _icon.icon = make_icon_image(_recording)
        status = "Recording" if _recording else "Idle"
        _icon.title = f"WorkdayTimelapse — {status} ({INTERVAL_MINUTES} min)"
        _icon.update_menu()


def interval_item(minutes: int):
    label = lambda _: f"{'✓ ' if INTERVAL_MINUTES == minutes else '   '}{minutes} min"
    return Item(label, lambda _, m=minutes: set_interval(m))


def build_menu():
    return (
        Item("▶ Start Recording", lambda: start_recording(), enabled=lambda _: not _recording),
        Item("⏹ Stop & Compile", lambda: stop_and_compile(), enabled=lambda _: _recording),
        pystray.Menu.SEPARATOR,
        Item("⏱ Interval", pystray.Menu(lambda: [interval_item(m) for m in INTERVAL_OPTIONS])),
        pystray.Menu.SEPARATOR,
        Item("📁 Open Screenshots", lambda: open_screenshots()),
        Item("🎬 Open Timelapses", lambda: open_timelapses()),
        pystray.Menu.SEPARATOR,
        Item("Quit", lambda: quit_app()),
        pystray.Menu.SEPARATOR,
        Item("made by yokai", lambda: os.startfile("https://github.com/Quido0")),
    )


def quit_app():
    global _recording
    if _recording:
        stop_and_compile()
    _icon.stop()


def main():
    global _icon
    ensure_dirs()

    threading.Thread(target=screenshot_loop, daemon=True).start()

    _icon = pystray.Icon(
        "workday-timelapse",
        make_icon_image(False),
        "WorkdayTimelapse — Idle",
        menu=pystray.Menu(build_menu)
    )
    _icon.run()


if __name__ == "__main__":
    main()
