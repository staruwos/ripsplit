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
  ```

## Usage

### GUI

Run the downloaded executable, or launch from source:

```bash
python ripsplitGUI.py
```

1. Select the input audio file (`.flac`, `.wav`, etc.).
2. Select a `toc.txt` or an EAC/XLD/Whipper `.log` file containing the TOC table.
3. Select your `tracks_description.xml` file.
4. Choose an output folder (defaults to a `tracks` folder next to the audio file).
5. Adjust output sample rate, bit depth, or channels if needed (defaults to `44100 Hz`, `16-bit`, `Stereo`).
6. Click **Split Tracks**.

### CLI

```bash
python ripsplit.py <audio_file> <toc_file> <xml_file> [options]
```

**Example:**

```bash
python ripsplit.py "album.flac" toc.txt tracks_description.xml -o ./tracks
```

**Options:**

| Flag | Default | Description |
| :--- | :--- | :--- |
| `-o`, `--output` | `output_tracks` | Output directory for split FLAC files |
| `-r`, `--sample-rate` | `44100` | Output sample rate in Hz |
| `-b`, `--bit-depth` | `16` | Output bit depth (`16` or `24`) |
| `-c`, `--channels` | `stereo` | Output channels (`mono`, `stereo`, `1`, or `2`) |

## Input File Formats

### TOC File (`toc.txt` or `.log`)

Accepts either a standalone TOC text file or a full EAC/XLD/Whipper extraction log. Non-table lines are ignored.

```text
     Track |   Start  |  Length  | Start sector | End sector
    ---------------------------------------------------------
        1  |  0:00.00 |  3:40.46 |         0    |    16545
        2  |  3:40.46 |  5:39.48 |     16546    |    42018
        3  |  9:20.19 |  3:52.74 |     42019    |    59492
```

### Metadata XML (`tracks_description.xml`)

Track numbers must match the track numbers in the TOC. If a track omits `<artist>`, it inherits the album `<artist>`.

```xml
<?xml version="1.0" encoding="UTF-8"?>
<album>
    <title>Album Title</title>
    <artist>Album Artist</artist>
    <year>1982</year>
    <genre>Soundtrack</genre>
    <tracks>
        <track number="1">
            <title>First Track</title>
        </track>
        <track number="2">
            <title>Second Track</title>
            <artist>Track-Specific Artist</artist>
        </track>
    </tracks>
</album>
```

Characters that are invalid in filenames (such as `/` or `:`) are preserved in the FLAC metadata tags and replaced with `_` in the output filenames.

## Building from Source

```bash
pip install pyinstaller
python -m PyInstaller --onefile --windowed --name RipSplit ripsplitGUI.py
```

The compiled binary will be output to `dist/`.

## License

MIT
