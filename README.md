# RipSplit

RipSplit splits single-file CD audio rips (FLAC, WAV, etc.) into individual FLAC tracks using a CD Table of Contents (TOC) and an XML metadata file.

Track boundaries are calculated directly from CD sector offsets (`1 sector = 588 samples` at 44.1 kHz) and cut with FFmpeg's `atrim` filter for sample-accurate splits.

## Requirements

- **FFmpeg** must be installed and available on your system `PATH`.
  - **Windows:** `winget install Gyan.FFmpeg`
  - **Ubuntu / Debian:** `sudo apt install ffmpeg`
  - **Arch Linux:** `sudo pacman -S ffmpeg`
- **Python 3.10+** (only required if running from source).

## Download

Pre-built standalone executables for Windows and Linux are available on the [Releases](../../releases) page.

- **Windows:** Download and run `RipSplit-Windows.exe`.
- **Linux:** Download `RipSplit-Linux`, make it executable, and run it:
  ```bash
  chmod +x RipSplit-Linux
  ./RipSplit-Linux
