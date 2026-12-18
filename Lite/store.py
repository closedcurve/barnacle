"""All app data in ONE JSON file, saved safely.

get(key, default) / set(key, value). Every set() saves at once: the file is
written to a temp file first and then renamed over the old one, so a crash
can never leave a half-written file. A file that will not load is moved
aside (data.corrupt-<time>.json) instead of being thrown away.
"""

import json
import os
import time
from pathlib import Path

DATA_DIR = Path.home() / "Library" / "Application Support" / "ConsoleLite"


class Store:
    def __init__(self, path=None):
        self.path = Path(path) if path else DATA_DIR / "data.json"
        self.data = {}
        self.load()

    def load(self):
        try:
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(self.data, dict):
                raise ValueError("not a JSON object")
        except FileNotFoundError:
            self.data = {}
        except ValueError:
            stamp = time.strftime("%Y%m%d-%H%M%S")
            try:
                self.path.rename(self.path.with_name("data.corrupt-%s.json" % stamp))
            except OSError:
                pass
            self.data = {}

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value):
        self.data[key] = value
        self.save()

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)

    # Export / Import (File menu): the whole data file, as is.
    def export_to(self, path):
        Path(path).write_text(json.dumps(self.data, indent=2), encoding="utf-8")

    def import_from(self, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("That file is not a Barnacle ConsoleLite export.")
        self.data = data
        self.save()
