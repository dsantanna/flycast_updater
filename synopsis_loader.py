"""Traducao de sinopses com cache, cancelamento e entrega na thread principal."""

import threading
import time
import weakref
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor

import dc_gamesdb


class SynopsisLoader:
    def __init__(self, app):
        self.app = app
        self._executor = ThreadPoolExecutor(max_workers=2)
        self._requests = weakref.WeakKeyDictionary()
        self._translations = OrderedDict()
        self._lock = threading.Lock()
        self._closed = False

    def _translate(self, text, language, cancelled):
        key = (text, language)
        with self._lock:
            entry = self._translations.get(key)
            if entry is not None and time.monotonic() < entry[0]:
                self._translations.move_to_end(key)
                return entry[1]
        result = dc_gamesdb.traduzir_texto(text, language, cancelar=cancelled)
        if not cancelled.is_set():
            with self._lock:
                self._translations[key] = (time.monotonic() + (3600 if result != text else 15), result)
                self._translations.move_to_end(key)
                while len(self._translations) > 128:
                    self._translations.popitem(last=False)
        return result

    def cancel(self, owner):
        previous = self._requests.pop(owner, None)
        if previous is not None:
            future, cancelled = previous
            cancelled.set()
            future.cancel()

    def request(self, owner, text, language, callback):
        self.cancel(owner)
        if self._closed:
            return
        language = (language or "pt")[:2]
        if language == "en" or not text or "Nenhuma sinopse" in text:
            return
        cancelled = threading.Event()
        future = self._executor.submit(self._translate, text, language, cancelled)
        request = (future, cancelled)
        self._requests[owner] = request

        def finish():
            if self._requests.get(owner) != request:
                return
            if not owner.winfo_exists():
                self.cancel(owner)
                return
            if not future.done():
                self.app.after(50, finish)
                return
            self._requests.pop(owner, None)
            try:
                result = future.result()
            except Exception:
                result = text
            if not cancelled.is_set():
                callback(result)

        self.app.after(50, finish)

    def close(self):
        self._closed = True
        for owner in list(self._requests):
            self.cancel(owner)
        self._executor.shutdown(wait=False, cancel_futures=True)
