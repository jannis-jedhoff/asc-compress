#!/usr/bin/env python3
"""ASC-Dateien rekursiv und verlustfrei als GZIP komprimieren."""

from __future__ import annotations

import gzip
import hashlib
import os
import queue
import shutil
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


CHUNK_SIZE = 1024 * 1024


def sha256_file(path: Path, *, gzip_file: bool = False) -> str:
    digest = hashlib.sha256()
    opener = gzip.open if gzip_file else open
    with opener(path, "rb") as stream:
        while chunk := stream.read(CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()


def asc_files(source: Path, output: Path) -> list[Path]:
    """ASC-Dateien finden; einen im Quellordner liegenden Output auslassen."""
    output_resolved = output.resolve()
    matches: list[Path] = []
    for root, dirs, files in os.walk(source):
        root_path = Path(root)
        dirs[:] = [
            name
            for name in dirs
            if (root_path / name).resolve() != output_resolved
        ]
        matches.extend(
            root_path / name for name in files if name.lower().endswith(".asc")
        )
    return sorted(matches)


def compress_verified(source_file: Path, target_file: Path) -> tuple[int, int]:
    """Datei atomar komprimieren und den entpackten Inhalt verifizieren."""
    target_file.parent.mkdir(parents=True, exist_ok=True)
    temporary = target_file.with_name(target_file.name + ".tmp")
    try:
        with source_file.open("rb") as source, temporary.open("wb") as raw_target:
            with gzip.GzipFile(
                filename="",
                mode="wb",
                fileobj=raw_target,
                compresslevel=9,
                mtime=0,
            ) as compressed:
                shutil.copyfileobj(source, compressed, length=CHUNK_SIZE)

        if sha256_file(source_file) != sha256_file(temporary, gzip_file=True):
            raise OSError("SHA-256-Prüfung fehlgeschlagen")

        temporary.replace(target_file)
        return source_file.stat().st_size, target_file.stat().st_size
    finally:
        temporary.unlink(missing_ok=True)


class CompressorApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("ASC-Dateien verlustfrei komprimieren")
        self.geometry("780x530")
        self.minsize(680, 460)

        self.source_var = tk.StringVar()
        self.output_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Bereit")
        self.events: queue.Queue[tuple] = queue.Queue()
        self.running = False

        self._build_ui()
        self.after(100, self._process_events)

    def _build_ui(self) -> None:
        frame = ttk.Frame(self, padding=16)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(6, weight=1)

        ttk.Label(frame, text="Eingabeordner mit ASC-Dateien:").grid(
            row=0, column=0, columnspan=3, sticky="w"
        )
        ttk.Entry(frame, textvariable=self.source_var).grid(
            row=1, column=0, columnspan=2, sticky="ew", pady=(4, 12)
        )
        ttk.Button(frame, text="Auswählen …", command=self._choose_source).grid(
            row=1, column=2, padx=(8, 0), pady=(4, 12)
        )

        ttk.Label(frame, text="Ausgabeordner:").grid(
            row=2, column=0, columnspan=3, sticky="w"
        )
        ttk.Entry(frame, textvariable=self.output_var).grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=(4, 12)
        )
        ttk.Button(frame, text="Auswählen …", command=self._choose_output).grid(
            row=3, column=2, padx=(8, 0), pady=(4, 12)
        )

        self.start_button = ttk.Button(
            frame, text="Komprimierung starten", command=self._start
        )
        self.start_button.grid(row=4, column=0, sticky="w")
        self.progress = ttk.Progressbar(frame, mode="determinate")
        self.progress.grid(row=4, column=1, columnspan=2, sticky="ew", padx=(12, 0))

        ttk.Label(frame, textvariable=self.status_var).grid(
            row=5, column=0, columnspan=3, sticky="w", pady=(12, 6)
        )
        self.log = tk.Text(frame, height=16, state="disabled", wrap="word")
        self.log.grid(row=6, column=0, columnspan=3, sticky="nsew")
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.log.yview)
        scrollbar.grid(row=6, column=3, sticky="ns")
        self.log.configure(yscrollcommand=scrollbar.set)

    def _choose_source(self) -> None:
        path = filedialog.askdirectory(title="Eingabeordner auswählen")
        if path:
            self.source_var.set(path)
            if not self.output_var.get():
                self.output_var.set(str(Path(path).with_name(Path(path).name + "_compressed")))

    def _choose_output(self) -> None:
        path = filedialog.askdirectory(title="Ausgabeordner auswählen")
        if path:
            self.output_var.set(path)

    def _start(self) -> None:
        source = Path(self.source_var.get()).expanduser()
        output_text = self.output_var.get().strip()
        if not source.is_dir():
            messagebox.showerror("Ungültige Eingabe", "Bitte einen vorhandenen Eingabeordner wählen.")
            return
        if not output_text:
            messagebox.showerror("Ungültige Ausgabe", "Bitte einen Ausgabeordner angeben.")
            return

        output = Path(output_text).expanduser()
        if source.resolve() == output.resolve():
            if not messagebox.askyesno(
                "Gleicher Ordner",
                "Die komprimierten Dateien werden neben den Originalen gespeichert. Fortfahren?",
            ):
                return

        self.running = True
        self.start_button.configure(state="disabled")
        self.progress.configure(value=0, maximum=1)
        self._clear_log()
        threading.Thread(
            target=self._worker, args=(source.resolve(), output.resolve()), daemon=True
        ).start()

    def _worker(self, source: Path, output: Path) -> None:
        try:
            files = asc_files(source, output)
            self.events.put(("found", len(files)))
            if not files:
                self.events.put(("done", 0, 0, 0, []))
                return

            original_total = compressed_total = 0
            errors: list[str] = []
            for index, source_file in enumerate(files, start=1):
                relative = source_file.relative_to(source)
                target = output / relative.parent / f"{relative.name}.gz"
                try:
                    original, compressed = compress_verified(source_file, target)
                    original_total += original
                    compressed_total += compressed
                    self.events.put(("file", index, relative, target))
                except Exception as exc:  # Einzelne Fehler stoppen nicht den gesamten Lauf.
                    errors.append(f"{relative}: {exc}")
                    self.events.put(("error", index, relative, str(exc)))
            self.events.put(
                ("done", len(files), original_total, compressed_total, errors)
            )
        except Exception as exc:
            self.events.put(("fatal", str(exc)))

    def _process_events(self) -> None:
        try:
            while True:
                event = self.events.get_nowait()
                kind = event[0]
                if kind == "found":
                    count = event[1]
                    self.progress.configure(maximum=max(count, 1))
                    self.status_var.set(f"{count} ASC-Datei(en) gefunden")
                elif kind == "file":
                    _, index, relative, _target = event
                    self.progress.configure(value=index)
                    self.status_var.set(f"Verarbeitet: {index}/{int(self.progress['maximum'])}")
                    self._append_log(f"OK: {relative} → {relative}.gz\n")
                elif kind == "error":
                    _, index, relative, error = event
                    self.progress.configure(value=index)
                    self._append_log(f"FEHLER: {relative}: {error}\n")
                elif kind == "done":
                    _, count, original, compressed, errors = event
                    self._finish(count, original, compressed, errors)
                elif kind == "fatal":
                    self.running = False
                    self.start_button.configure(state="normal")
                    self.status_var.set("Abbruch wegen eines Fehlers")
                    messagebox.showerror("Fehler", event[1])
        except queue.Empty:
            pass
        self.after(100, self._process_events)

    def _finish(
        self, count: int, original: int, compressed: int, errors: list[str]
    ) -> None:
        self.running = False
        self.start_button.configure(state="normal")
        successful = count - len(errors)
        if original:
            saving = (1 - compressed / original) * 100
            summary = (
                f"{successful}/{count} Datei(en) erfolgreich und bytegenau geprüft.\n"
                f"Original: {original / 1024**2:.2f} MiB\n"
                f"Komprimiert: {compressed / 1024**2:.2f} MiB\n"
                f"Ersparnis: {saving:.2f} %"
            )
        elif count == 0:
            summary = "Keine ASC-Dateien gefunden."
        else:
            summary = f"Keine Datei erfolgreich komprimiert ({len(errors)} Fehler)."
        self.status_var.set(summary.replace("\n", " | "))
        if errors:
            messagebox.showwarning("Komprimierung beendet", summary)
        else:
            messagebox.showinfo("Komprimierung abgeschlossen", summary)

    def _append_log(self, text: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", text)
        self.log.see("end")
        self.log.configure(state="disabled")

    def _clear_log(self) -> None:
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")


if __name__ == "__main__":
    CompressorApp().mainloop()
