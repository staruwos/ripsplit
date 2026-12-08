import os
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import ripsplit


class RipSplitApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("RipSplit - Audio Splitter")
        self.geometry("680x540")
        self.minsize(620, 480)
        self.resizable(True, True)

        # Apply native OS theme where available
        style = ttk.Style(self)
        for theme in ("vista", "aqua", "clam"):
            if theme in style.theme_names():
                style.theme_use(theme)
                break

        self.audio_var = tk.StringVar()
        self.toc_var = tk.StringVar()
        self.xml_var = tk.StringVar()
        self.out_var = tk.StringVar()

        self.sample_rate_var = tk.StringVar(value="44100")
        self.bit_depth_var = tk.StringVar(value="16")
        self.channels_var = tk.StringVar(value="Stereo")

        self.is_running = False
        self._build_ui()
        self._check_ffmpeg()

    def _build_ui(self):
        main = ttk.Frame(self, padding=16)
        main.pack(fill=tk.BOTH, expand=True)
        main.columnconfigure(1, weight=1)

        # --- Section 1: Input & Output Files ---
        files_frame = ttk.LabelFrame(main, text="Files", padding=12)
        files_frame.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 12))
        files_frame.columnconfigure(1, weight=1)

        self._add_file_row(files_frame, 0, "Audio File:", self.audio_var, self._browse_audio)
        self._add_file_row(files_frame, 1, "TOC / EAC Log:", self.toc_var, self._browse_toc)
        self._add_file_row(files_frame, 2, "Metadata XML:", self.xml_var, self._browse_xml)
        self._add_file_row(files_frame, 3, "Output Folder:", self.out_var, self._browse_out)

        # --- Section 2: Audio Format Overrides ---
        fmt_frame = ttk.LabelFrame(main, text="Output Format (CD Default: 44.1 kHz / 16-bit / Stereo)", padding=12)
        fmt_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(0, 12))

        ttk.Label(fmt_frame, text="Sample Rate (Hz):").grid(row=0, column=0, sticky="w", padx=(0, 6))
        sr_combo = ttk.Combobox(
            fmt_frame,
            textvariable=self.sample_rate_var,
            values=["44100", "48000", "88200", "96000"],
            width=10,
        )
        sr_combo.grid(row=0, column=1, sticky="w", padx=(0, 18))

        ttk.Label(fmt_frame, text="Bit Depth:").grid(row=0, column=2, sticky="w", padx=(0, 6))
        bd_combo = ttk.Combobox(
            fmt_frame,
            textvariable=self.bit_depth_var,
            values=["16", "24"],
            state="readonly",
            width=6,
        )
        bd_combo.grid(row=0, column=3, sticky="w", padx=(0, 18))

        ttk.Label(fmt_frame, text="Channels:").grid(row=0, column=4, sticky="w", padx=(0, 6))
        ch_combo = ttk.Combobox(
            fmt_frame,
            textvariable=self.channels_var,
            values=["Stereo", "Mono"],
            state="readonly",
            width=8,
        )
        ch_combo.grid(row=0, column=5, sticky="w")

        # --- Section 3: Controls & Progress ---
        ctrl_frame = ttk.Frame(main)
        ctrl_frame.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(0, 10))
        ctrl_frame.columnconfigure(0, weight=1)

        self.progress = ttk.Progressbar(ctrl_frame, mode="determinate")
        self.progress.grid(row=0, column=0, sticky="ew", padx=(0, 10))

        self.open_btn = ttk.Button(ctrl_frame, text="Open Folder", command=self._open_output_folder, state=tk.DISABLED)
        self.open_btn.grid(row=0, column=1, padx=(0, 8))

        self.run_btn = ttk.Button(ctrl_frame, text="Split Tracks", command=self._start_split)
        self.run_btn.grid(row=0, column=2)

        # --- Section 4: Status Log ---
        log_frame = ttk.LabelFrame(main, text="Log", padding=8)
        log_frame.grid(row=3, column=0, columnspan=3, sticky="nsew")
        main.rowconfigure(3, weight=1)
        log_frame.rowconfigure(0, weight=1)
        log_frame.columnconfigure(0, weight=1)

        self.log_text = tk.Text(log_frame, height=10, state=tk.DISABLED, wrap=tk.WORD, font=("Consolas", 9))
        self.log_text.grid(row=0, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.log_text.configure(yscrollcommand=scrollbar.set)

    def _add_file_row(self, parent, row, label, var, command):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=4, padx=(0, 8))
        ttk.Entry(parent, textvariable=var).grid(row=row, column=1, sticky="ew", pady=4, padx=(0, 8))
        ttk.Button(parent, text="Browse...", command=command, width=10).grid(row=row, column=2, pady=4)

    def _check_ffmpeg(self):
        if shutil.which("ffmpeg") is None:
            self._log("WARNING: 'ffmpeg' was not found on your system PATH.")
            self._log("Please install FFmpeg before splitting tracks.")

    def _browse_audio(self):
        path = filedialog.askopenfilename(
            title="Select Ripped Audio File",
            filetypes=[("Audio Files", "*.flac *.wav *.ape *.wv"), ("All Files", "*.*")],
        )
        if path:
            self.audio_var.set(path)
            if not self.out_var.get():
                self.out_var.set(str(Path(path).parent / "tracks"))

    def _browse_toc(self):
        path = filedialog.askopenfilename(
            title="Select TOC or EAC Log File",
            filetypes=[("TOC / Log Files", "*.txt *.log"), ("All Files", "*.*")],
        )
        if path:
            self.toc_var.set(path)

    def _browse_xml(self):
        path = filedialog.askopenfilename(
            title="Select Tracks Description XML",
            filetypes=[("XML Files", "*.xml"), ("All Files", "*.*")],
        )
        if path:
            self.xml_var.set(path)

    def _browse_out(self):
        path = filedialog.askdirectory(title="Select Output Folder")
        if path:
            self.out_var.set(path)

    def _log(self, message: str):
        def append():
            self.log_text.configure(state=tk.NORMAL)
            self.log_text.insert(tk.END, message + "\n")
            self.log_text.see(tk.END)
            self.log_text.configure(state=tk.DISABLED)

        self.after(0, append)

    def _set_progress(self, value: float, maximum: float):
        self.after(0, lambda: self.progress.configure(value=value, maximum=maximum))

    def _open_output_folder(self):
        out_path = Path(self.out_var.get())
        if out_path.exists():
            if sys.platform == "win32":
                os.startfile(out_path)
            elif sys.platform == "darwin":
                subprocess.run(["open", str(out_path)])
            else:
                subprocess.run(["xdg-open", str(out_path)])

    def _start_split(self):
        if self.is_running:
            return

        audio_path = Path(self.audio_var.get().strip())
        toc_path = Path(self.toc_var.get().strip())
        xml_path = Path(self.xml_var.get().strip())
        out_dir = Path(self.out_var.get().strip())

        if not audio_path.is_file():
            messagebox.showerror("Missing File", "Please select a valid audio file.")
            return
        if not toc_path.is_file():
            messagebox.showerror("Missing File", "Please select a valid TOC / log file.")
            return
        if not xml_path.is_file():
            messagebox.showerror("Missing File", "Please select a valid metadata XML file.")
            return
        if not str(out_dir):
            messagebox.showerror("Missing Folder", "Please select an output folder.")
            return

        try:
            sample_rate = int(self.sample_rate_var.get())
            bit_depth = int(self.bit_depth_var.get())
        except ValueError:
            messagebox.showerror("Invalid Format", "Sample rate must be a valid number (e.g., 44100).")
            return

        channels = self.channels_var.get().lower()

        self.is_running = True
        self.run_btn.configure(state=tk.DISABLED)
        self.open_btn.configure(state=tk.DISABLED)
        self._set_progress(0, 100)

        thread = threading.Thread(
            target=self._run_worker,
            args=(audio_path, toc_path, xml_path, out_dir, sample_rate, bit_depth, channels),
            daemon=True,
        )
        thread.start()

    def _run_worker(self, audio_path, toc_path, xml_path, out_dir, sample_rate, bit_depth, channels):
        try:
            self._log(f"Reading TOC: {toc_path.name}")
            toc = ripsplit.parse_toc(toc_path)

            self._log(f"Reading metadata: {xml_path.name}")
            album_meta, tracks_meta = ripsplit.parse_metadata_xml(xml_path)

            out_dir.mkdir(parents=True, exist_ok=True)
            total_tracks = len(toc)
            self._set_progress(0, total_tracks)

            channel_count = ripsplit.CHANNEL_MAP[channels]
            bit_flags = ripsplit.BIT_DEPTH_FLAGS[bit_depth]
            creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

            self._log(f"Splitting {total_tracks} tracks -> {out_dir}")
            self._log("-" * 55)

            for idx, entry in enumerate(toc, start=1):
                t_num = entry["track"]
                start_sample = entry["start_sector"] * ripsplit.SAMPLES_PER_SECTOR
                end_sample = (entry["end_sector"] + 1) * ripsplit.SAMPLES_PER_SECTOR

                t_meta = tracks_meta.get(
                    t_num,
                    {"title": f"Track {t_num:02d}", "artist": album_meta["album_artist"]},
                )
                safe_title = ripsplit.sanitize_filename(t_meta["title"])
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

                self._log(f"[{idx:02d}/{total_tracks:02d}] {out_file.name}")
                subprocess.run(cmd, check=True, creationflags=creationflags)
                self._set_progress(idx, total_tracks)

            self._log("-" * 55)
            self._log("Done! All tracks extracted successfully.")
            self.after(0, lambda: self.open_btn.configure(state=tk.NORMAL))
            self.after(0, lambda: messagebox.showinfo("Complete", f"Successfully split {total_tracks} tracks!"))

        except Exception as exc:
            self._log(f"ERROR: {exc}")
            self.after(0, lambda: messagebox.showerror("Error", str(exc)))
        finally:
            self.is_running = False
            self.after(0, lambda: self.run_btn.configure(state=tk.NORMAL))


if __name__ == "__main__":
    app = RipSplitApp()
    app.mainloop()