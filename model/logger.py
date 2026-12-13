"""Utilitas untuk menyimpan hasil tiap run: folder bertimestamp + salinan isi terminal."""
import os
import sys
from datetime import datetime


def make_run_dir(base_dir):
    """Buat folder output/YYYY-MM-DD_HH-MM-SS (pakai '-' karena ':' dilarang di nama folder Windows)."""
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    run_dir = os.path.join(base_dir, stamp)
    n = 1
    while os.path.exists(run_dir):          # jaga-jaga kalau dua run di detik yang sama
        n += 1
        run_dir = os.path.join(base_dir, f"{stamp}_{n}")
    os.makedirs(run_dir)
    return run_dir


class Tee:
    """Tulis ke terminal DAN ke file log secara bersamaan."""

    def __init__(self, stream, log_file):
        self.stream = stream
        self.log_file = log_file

    def write(self, text):
        self.stream.write(text)
        self.log_file.write(text)
        return len(text)

    def flush(self):
        self.stream.flush()
        self.log_file.flush()

    def __getattr__(self, name):            # isatty(), encoding, dll. diteruskan ke stream asli
        return getattr(self.stream, name)
