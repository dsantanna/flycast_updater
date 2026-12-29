"""Cache limitado de imagens PIL; objetos de interface ficam na thread principal."""

import os
import threading
from collections import OrderedDict


class ResizedImageCache:
    def __init__(self, max_bytes=32 * 1024 * 1024, max_entries=256):
        if max_bytes <= 0 or max_entries <= 0:
            raise ValueError("Os limites do cache devem ser positivos.")
        self.max_bytes = max_bytes
        self.max_entries = max_entries
        self._images = OrderedDict()
        self._bytes = 0
        self._lock = threading.Lock()

    def get(self, path, size):
        from PIL import Image

        path = os.path.normcase(os.path.realpath(path))
        size = tuple(size)
        info = os.stat(path)
        key = (path, info.st_mtime_ns, info.st_size, size)
        with self._lock:
            if key in self._images:
                self._images.move_to_end(key)
                return self._images[key]

        # Disco e redimensionamento ficam fora do lock para permitir trabalho paralelo.
        with Image.open(path) as original:
            image = original.convert("RGBA").resize(size, Image.Resampling.LANCZOS)
        weight = image.width * image.height * 4
        if weight > self.max_bytes:
            return image

        with self._lock:
            if key in self._images:
                self._images.move_to_end(key)
                return self._images[key]
            self._images[key] = image
            self._bytes += weight
            while self._bytes > self.max_bytes or len(self._images) > self.max_entries:
                _, removed = self._images.popitem(last=False)
                self._bytes -= removed.width * removed.height * 4
        return image

    def clear(self):
        with self._lock:
            self._images.clear()
            self._bytes = 0
