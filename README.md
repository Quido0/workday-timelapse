# WorkdayTimelapse 🎬

Automatically capture your workday and compile it into a satisfying timelapse video.

Every 5 minutes, a screenshot is silently saved. At the end of the day, one click compiles everything into an `.mp4`.

![demo](demo.gif)

## Features

- 🔴 Minimal tray icon — red when recording, grey when idle
- 📸 Screenshots every 5 minutes (configurable)
- 🎬 One-click compile to MP4 via ffmpeg
- 💾 Screenshots resized to 1280×720 to save space
- 📁 Quick access to screenshots and timelapse folders

## Requirements

- Python 3.9+
- [ffmpeg](https://ffmpeg.org/download.html) — must be in PATH

## Install & Run

```bash
pip install -r requirements.txt
python main.py
```

## Build standalone .exe

```bash
build.bat
```

## Usage

1. Run the app — tray icon appears (grey = idle)
2. Right-click → **Start Recording**
3. Work normally. Screenshots taken silently every 5 min.
4. End of day: right-click → **Stop & Compile**
5. Timelapse opens automatically in `~/workday-timelapse/timelapses/`

## Configuration

Edit `main.py` line 14:
```python
INTERVAL_MINUTES = 5  # change to 1, 2, 10, etc.
```

## Privacy

Everything stays **100% local**. No uploads, no telemetry.
