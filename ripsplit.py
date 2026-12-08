import argparse
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

SAMPLES_PER_SECTOR = 588  # 44100 Hz / 75 frames per second (CD-DA standard)

CHANNEL_MAP = {
    "mono": "1",
    "stereo": "2",
    "1": "1",
    "2": "2",
}

BIT_DEPTH_FLAGS = {
    16: ["-sample_fmt", "s16"],
    24: ["-sample_fmt", "s32", "-bits_per_raw_sample", "24"],
}


def parse_toc(toc_path: Path) -> list[dict]:
    """Parses an EAC/XLD/Whipper style TOC table."""
    tracks = []
    pattern = re.compile(
        r"^\s*(\d+)\s*\|\s*[\d:.]+\s*\|\s*[\d:.]+\s*\|\s*(\d+)\s*\|\s*(\d+)"
    )

    with toc_path.open("r", encoding="utf-8") as f:
        for line in f:
            match = pattern.match(line)
            if match:
                tracks.append({
                    "track": int(match.group(1)),
                    "start_sector": int(match.group(2)),
                    "end_sector": int(match.group(3)),
                })

    if not tracks:
        raise ValueError(f"No valid TOC entries found in {toc_path}")
    return tracks


def parse_metadata_xml(xml_path: Path) -> tuple[dict, dict[int, dict]]:
    """Parses album-level and track-level metadata from tracks_description.xml."""
    tree = ET.parse(xml_path)
    root = tree.getroot()

    album_meta = {
        "album": root.findtext("title", default="").strip(),
        "album_artist": root.findtext("artist", default="").strip(),
        "date": root.findtext("year", default="").strip(),
        "genre": root.findtext("genre", default="").strip(),
    }

    tracks_meta = {}
    for track_el in root.findall(".//track"):
        num_str = track_el.get("number") or track_el.findtext("number")
        if not num_str:
            continue
        track_num = int(num_str.strip())
        tracks_meta[track_num] = {
            "title": track_el.findtext("title", default=f"Track {track_num:02d}").strip(),
            "artist": track_el.findtext("artist", default=album_meta["album_artist"]).strip(),
        }

    return album_meta, tracks_meta


def sanitize_filename(name: str) -> str:
    """Removes characters that are invalid in filenames."""
    return re.sub(r'[<>:"/\\|?*]', "_", name).strip()


def split_audio(
    audio_path: Path,
    toc: list[dict],
    album_meta: dict,
    tracks_meta: dict,
    out_dir: Path,
    sample_rate: int = 44100,
    bit_depth: int = 16,
    channels: str = "stereo",
):
    out_dir.mkdir(parents=True, exist_ok=True)
    total_tracks = len(toc)
    channel_count = CHANNEL_MAP[channels.lower()]
    bit_flags = BIT_DEPTH_FLAGS[bit_depth]

    for entry in toc:
        t_num = entry["track"]
        start_sample = entry["start_sector"] * SAMPLES_PER_SECTOR
        end_sample = (entry["end_sector"] + 1) * SAMPLES_PER_SECTOR

        t_meta = tracks_meta.get(
            t_num,
            {"title": f"Track {t_num:02d}", "artist": album_meta["album_artist"]},
        )
        safe_title = sanitize_filename(t_meta["title"])
        out_file = out_dir / f"{t_num:02d} - {safe_title}.flac"

        metadata_tags = {
            "title": t_meta["title"],
            "artist": t_meta["artist"],
            "album": album_meta["album"],
            "album_artist": album_meta["album_artist"],
            "date": album_meta["date"],
            "genre": album_meta["genre"],
            "track": f"{t_num}/{total_tracks}",
        }

        cmd = [
            "ffmpeg",
            "-y",
            "-v", "error",
            "-i", str(audio_path),
            "-af", f"atrim=start_sample={start_sample}:end_sample={end_sample},asetpts=PTS-STARTPTS",
            "-ar", str(sample_rate),
            "-ac", channel_count,
            *bit_flags,
            "-c:a", "flac",
            "-compression_level", "8",
        ]

        for key, value in metadata_tags.items():
            if value:
                cmd.extend(["-metadata", f"{key}={value}"])

        cmd.append(str(out_file))

        print(f"Extracting [{t_num:02d}/{total_tracks:02d}]: {out_file.name}")
        subprocess.run(cmd, check=True)


def main():
    parser = argparse.ArgumentParser(
        description="Split a ripped CD FLAC using toc.txt and tracks_description.xml."
    )
    parser.add_argument("audio", type=Path, help="Path to the big input .flac file")
    parser.add_argument("toc", type=Path, help="Path to toc.txt")
    parser.add_argument("xml", type=Path, help="Path to tracks_description.xml")
    parser.add_argument("-o", "--output", type=Path, default=Path("output_tracks"), help="Output directory")

    # Sample format overrides (defaults: 44100 Hz, 16-bit, stereo)
    parser.add_argument("-r", "--sample-rate", type=int, default=44100, help="Output sample rate in Hz (default: 44100)")
    parser.add_argument("-b", "--bit-depth", type=int, choices=[16, 24], default=16, help="Output bit depth (default: 16)")
    parser.add_argument("-c", "--channels", choices=["mono", "stereo", "1", "2"], default="stereo", help="Output channels (default: stereo)")

    args = parser.parse_args()

    toc = parse_toc(args.toc)
    album_meta, tracks_meta = parse_metadata_xml(args.xml)
    split_audio(
        args.audio,
        toc,
        album_meta,
        tracks_meta,
        args.output,
        sample_rate=args.sample_rate,
        bit_depth=args.bit_depth,
        channels=args.channels,
    )
    print("Done.")


if __name__ == "__main__":
    main()