"""Cache de arquivos JSON com invalidacao por versao e copias para os leitores."""

import copy
import json
import os
import threading
from collections import OrderedDict


class JsonFileCache:
    def __init__(self, max_entries=8):
        if max_entries <= 0:
            raise ValueError("O limite de arquivos deve ser positivo.")
        self.max_entries = max_entries
        self._entries = OrderedDict()
        self._lock = threading.Lock()

    @staticmethod
    def signature(path):
        path = os.path.normcase(os.path.realpath(path))
        try:
            stat = os.stat(path)
        except OSError:
            return path, None, None
        return path, stat.st_mtime_ns, stat.st_size

    def load(self, path, default=None):
        signature = self.signature(path)
        if signature[1] is None:
            return copy.deepcopy(default)
        with self._lock:
            entry = self._entries.get(signature[0])
            if entry is not None and entry[0] == signature:
                self._entries.move_to_end(signature[0])
                return copy.deepcopy(entry[1])
        try:
            with open(path, "r", encoding="utf-8") as source:
                data = json.load(source)
        except (OSError, ValueError):
            return copy.deepcopy(default)
        # Um escritor pode ter substituido o arquivo durante a leitura.
        if self.signature(path) == signature:
            with self._lock:
                self._entries[signature[0]] = (signature, data)
                self._entries.move_to_end(signature[0])
                while len(self._entries) > self.max_entries:
                    self._entries.popitem(last=False)
        return copy.deepcopy(data)


json_files = JsonFileCache()
