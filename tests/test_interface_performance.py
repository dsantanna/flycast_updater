"""Execute com: python -B -m unittest discover -s tests -v

Os testes usam imagens e XML temporarios, filas simuladas e respostas de rede
locais. Nenhuma janela e aberta e nenhuma chamada externa e realizada.
"""

import ast
import json
import os
from pathlib import Path
import queue
import tempfile
import threading
import unittest
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import Mock, patch

from PIL import Image

import dc_gamesdb
import game_launcher
from image_cache import ResizedImageCache


class ImageCacheTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.paths = []
        for i, color in enumerate(("red", "green", "blue")):
            path = self.root / f"image-{i}.bmp"
            Image.new("RGB", (24, 24), color).save(path)
            self.paths.append(path)

    def test_reuses_decoded_image_and_separates_sizes(self):
        cache = ResizedImageCache()
        with patch("PIL.Image.open", wraps=Image.open) as opened:
            first = cache.get(self.paths[0], (20, 20))
            self.assertIs(cache.get(self.paths[0], (20, 20)), first)
            self.assertIsNot(cache.get(self.paths[0], (10, 10)), first)
            self.assertEqual(opened.call_count, 2)
        self.assertEqual(first.mode, "RGBA")

    def test_refreshes_changed_file(self):
        cache = ResizedImageCache()
        first = cache.get(self.paths[0], (20, 20))
        before = self.paths[0].stat()
        Image.new("RGB", (24, 24), "blue").save(self.paths[0])
        os.utime(self.paths[0], ns=(before.st_atime_ns, before.st_mtime_ns + 2000000000))
        second = cache.get(self.paths[0], (20, 20))
        self.assertIsNot(second, first)
        self.assertEqual(second.getpixel((0, 0)), (0, 0, 255, 255))

    def test_lru_and_byte_limit_preserve_images_still_in_use(self):
        cache = ResizedImageCache(max_entries=10, max_bytes=3200)
        first = cache.get(self.paths[0], (20, 20))
        second = cache.get(self.paths[1], (20, 20))
        self.assertIs(cache.get(self.paths[0], (20, 20)), first)
        cache.get(self.paths[2], (20, 20))
        self.assertEqual(cache._bytes, 3200)
        self.assertEqual(first.getpixel((0, 0)), (255, 0, 0, 255))
        self.assertIsNot(cache.get(self.paths[1], (20, 20)), second)

    def test_entry_limit_and_oversized_image(self):
        cache = ResizedImageCache(max_entries=1)
        for path in self.paths:
            cache.get(path, (20, 20))
        self.assertEqual(len(cache._images), 1)
        small = ResizedImageCache(max_bytes=100)
        self.assertEqual(small.get(self.paths[0], (20, 20)).size, (20, 20))
        self.assertEqual(small._bytes, 0)
        self.assertFalse(small._images)

    def test_parallel_requests_account_for_one_entry(self):
        cache = ResizedImageCache()
        with ThreadPoolExecutor(max_workers=6) as pool:
            images = list(pool.map(lambda _: cache.get(self.paths[0], (20, 20)), range(18)))
        self.assertTrue(all(image is images[0] for image in images))
        self.assertEqual(cache._bytes, 1600)
        cache.clear()
        self.assertEqual(cache._bytes, 0)

    def test_invalid_image_is_not_cached(self):
        bad = self.root / "broken.png"
        bad.write_bytes(b"invalid")
        cache = ResizedImageCache()
        with self.assertRaises(OSError):
            cache.get(bad, (20, 20))
        self.assertFalse(cache._images)


class MetadataIndexTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "DC-game.xml"
        self.path.write_text(
            '<datafile><game name="ROM First"><manufacturer>First</manufacturer></game>'
            '<game name="Sonic Adventure"><manufacturer>SEGA</manufacturer></game>'
            '<game name="sonic-adventure"><manufacturer>Duplicate</manufacturer></game>'
            '<game name="Sonic Adventure 2"><manufacturer>Sequel</manufacturer></game>'
            '</datafile>', encoding="utf-8",
        )
        dc_gamesdb._carregar_xml_cache.cache_clear()

    def test_exact_duplicate_and_rom_precedence(self):
        find = dc_gamesdb.localizar_jogo_xml
        self.assertEqual(find(self.path, "sonicadventure", "").findtext("manufacturer"), "SEGA")
        self.assertEqual(find(self.path, "sonicadventure", "romfirst").findtext("manufacturer"), "First")
        self.assertEqual(find(self.path, "missing", "sonicadventure2").findtext("manufacturer"), "Sequel")

    def test_partial_matching_and_missing_name(self):
        self.assertEqual(
            dc_gamesdb.localizar_jogo_xml(self.path, "sonicadventureusa", "").findtext("manufacturer"),
            "SEGA",
        )
        self.assertIsNone(dc_gamesdb.localizar_jogo_xml(self.path, "missinggame", "unknown"))

    def test_repeated_queries_do_not_parse_or_normalize_again(self):
        dc_gamesdb.localizar_jogo_xml(self.path, "sonicadventure", "")
        with patch.object(dc_gamesdb.ET, "parse", side_effect=AssertionError("XML relido")), \
             patch.object(dc_gamesdb, "simplificar", side_effect=AssertionError("Nomes recalculados")):
            for _ in range(10):
                self.assertIsNotNone(dc_gamesdb.localizar_jogo_xml(self.path, "sonicadventure", ""))

    def test_index_refresh_and_root_api(self):
        first = dc_gamesdb.carregar_xml(self.path)
        before = self.path.stat()
        self.path.write_text('<datafile><game name="New"><manufacturer>New</manufacturer></game></datafile>')
        os.utime(self.path, ns=(before.st_atime_ns, before.st_mtime_ns + 2000000000))
        self.assertIsNot(dc_gamesdb.carregar_xml(self.path), first)
        self.assertIsNone(dc_gamesdb.localizar_jogo_xml(self.path, "sonicadventure", ""))
        self.assertIsNotNone(dc_gamesdb.localizar_jogo_xml(self.path, "new", ""))


class CoverRenderingTests(unittest.TestCase):
    def setUp(self):
        tree = ast.parse(Path(game_launcher.__file__).read_bytes())
        scan = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "escanear_jogos")
        methods = [n for n in scan.body if isinstance(n, ast.FunctionDef)
                   and n.name in ("aplicar_capa", "carregar_imagem_async")]
        self.prepared = Image.new("RGBA", (20, 20))
        self.manager = SimpleNamespace(
            _geracao_grade=1, _cache_imagens=SimpleNamespace(get=Mock(return_value=self.prepared)),
            app=SimpleNamespace(after=Mock()),
        )
        self.ctk = SimpleNamespace(CTkImage=Mock(return_value="ctk-image"), CTkFont=Mock())
        self.ns = dict(self=self.manager, geracao=1, ctk=self.ctk, os=os)
        exec(compile(ast.Module(body=methods, type_ignores=[]), "cover_callbacks", "exec"), self.ns)

    def test_worker_delivers_pil_and_main_callback_builds_ctk_image(self):
        widget = Mock()
        widget.winfo_exists.return_value = True
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "cover.png"
            path.write_bytes(b"placeholder")
            with ThreadPoolExecutor(max_workers=1) as pool:
                pool.submit(self.ns['carregar_imagem_async'], [str(path)], widget, 'game', 'game', 20).result()
        self.ctk.CTkImage.assert_not_called()
        self.manager._cache_imagens.get.assert_called_once_with(str(path), (20, 20))
        args = self.manager.app.after.call_args.args
        self.assertIs(args[3], self.prepared)
        args[1](*args[2:])
        self.ctk.CTkImage.assert_called_once()
        widget.configure.assert_called_once_with(image="ctk-image", text="")

    def test_stale_or_destroyed_widget_does_not_build_visual_image(self):
        widget = Mock()
        self.manager._geracao_grade = 2
        self.ns['aplicar_capa'](widget, self.prepared)
        self.ns['carregar_imagem_async']([], widget, 'game', 'game', 20)
        self.manager._cache_imagens.get.assert_not_called()
        self.manager.app.after.assert_not_called()
        self.manager._geracao_grade = 1
        widget.winfo_exists.return_value = False
        self.ns['aplicar_capa'](widget, self.prepared)
        self.ctk.CTkImage.assert_not_called()
        widget.configure.assert_not_called()


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.manager = object.__new__(game_launcher.GameLibraryManager)
        self.manager._ra_sync_cache = OrderedDict()
        self.manager._ra_sync_em_andamento = False
        self.manager._ra_sync_solicitada = None
        self.manager._ra_cache_geracao = 0
        self.pending = queue.Queue()
        self.threads = []
        self.main = threading.get_ident()
        self.now = 0
        self.exists = True

        def main_only(*args):
            self.assertEqual(threading.get_ident(), self.main)

        def after(ms, callback, *args):
            main_only()
            self.pending.put(lambda: callback(*args))

        self.manager.app = SimpleNamespace(
            after=after, log=Mock(side_effect=main_only),
            winfo_exists=lambda: self.exists,
        )
        self.manager._desenhar_ra_labels = Mock(side_effect=main_only)
        real_thread = threading.Thread

        def create_thread(**kwargs):
            thread = real_thread(**kwargs)
            self.threads.append(thread)
            return thread

        self.clock = patch("game_launcher.time.monotonic", side_effect=lambda: self.now)
        self.clock.start()
        self.addCleanup(self.clock.stop)
        self.factory = patch("game_launcher.threading.Thread", side_effect=create_thread)
        self.factory.start()
        self.addCleanup(self.factory.stop)

        def fetch(*args):
            self.assertNotEqual(threading.get_ident(), self.main)
            return {"Game": {"score": "10"}}, ["sync ok"], True

        self.manager._buscar_dados_retroachievements = Mock(side_effect=fetch)

    def drain(self):
        for _ in range(20):
            for thread in self.threads:
                thread.join(5)
                self.assertFalse(thread.is_alive())
            try:
                callback = self.pending.get_nowait()
            except queue.Empty:
                return
            callback()
        self.fail("Polling nao terminou")

    def request(self, user="user", hardcore=False):
        self.manager.sincronizar_retroachievements(user, "key", hardcore, ".")

    def test_one_worker_and_recent_results(self):
        for _ in range(8):
            self.request()
        self.drain()
        self.request()
        self.assertEqual(len(self.threads), 1)
        self.assertEqual(self.manager._buscar_dados_retroachievements.call_count, 1)

    def test_expiry_requeries(self):
        self.request()
        self.drain()
        self.now = 61
        self.request()
        self.drain()
        self.assertEqual(len(self.threads), 2)

    def test_mode_change_reuses_same_response(self):
        self.request()
        self.request(hardcore=True)
        self.drain()
        self.assertEqual(len(self.threads), 1)
        args = self.manager._desenhar_ra_labels.call_args.args
        self.assertTrue(args[1])
        self.assertEqual(args[2], " (Hardcore)")

    def test_account_change_waits_for_first_worker(self):
        self.request("first")
        self.request("second")
        self.assertEqual(len(self.threads), 1)
        self.drain()
        self.assertEqual(len(self.threads), 2)
        calls = self.manager._buscar_dados_retroachievements.call_args_list
        self.assertEqual([call.args[0] for call in calls], ["first", "second"])
        self.assertEqual(self.manager._desenhar_ra_labels.call_count, 1)

    def test_invalidating_discards_inflight_result(self):
        self.request()
        self.manager.invalidar_cache_ra()
        self.drain()
        self.assertEqual(len(self.threads), 2)
        self.assertEqual(self.manager._desenhar_ra_labels.call_count, 1)

    def test_failure_has_short_retry_interval(self):
        self.manager._buscar_dados_retroachievements.side_effect = OSError("offline")
        self.request()
        self.drain()
        self.request()
        self.assertEqual(len(self.threads), 1)
        self.now = 16
        self.request()
        self.drain()
        self.assertEqual(len(self.threads), 2)
        self.assertFalse(self.manager._ra_sync_em_andamento)

    def test_cache_limit_and_closed_window(self):
        for i in range(6):
            self.request(str(i))
            self.drain()
        self.assertEqual(len(self.manager._ra_sync_cache), 4)
        self.request("last")
        self.exists = False
        self.manager._desenhar_ra_labels.reset_mock()
        self.drain()
        self.manager._desenhar_ra_labels.assert_not_called()


class AchievementPreparationTests(unittest.TestCase):
    def test_preparation_uses_worker_cache_and_handles_badges(self):
        manager = object.__new__(game_launcher.GameLibraryManager)
        manager._cache_imagens = ResizedImageCache()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            Image.new("RGB", (100, 100), "red").save(root / "one.png")
            Image.new("RGB", (100, 100), "blue").save(root / "two_lock.png")
            (root / "bad_lock.png").write_bytes(b"invalid")
            achievements = [
                {"BadgeName": "one", "DateEarned": "2026-12-01"},
                {"BadgeName": "one", "DateEarned": "2026-12-01"},
                {"BadgeName": "two"}, {"BadgeName": "missing"},
                {"BadgeName": "bad"}, {"BadgeName": ""},
            ]
            with ThreadPoolExecutor(max_workers=1) as executor:
                images, warnings = executor.submit(
                    manager._preparar_icones_conquistas, achievements, folder,
                ).result()
            self.assertEqual(set(images), {"one.png", "two_lock.png"})
            self.assertEqual(images["one.png"].size, (64, 64))
            self.assertEqual(len(warnings), 1)

    def test_gallery_draw_has_no_image_file_or_network_work(self):
        source = Path(game_launcher.__file__).read_bytes()
        tree = ast.parse(source)
        gallery = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "exibir_janela_conquistas")
        worker = next(n for n in gallery.body if isinstance(n, ast.FunctionDef) and n.name == "rotina_carregamento")
        draw = next(n for n in worker.body if isinstance(n, ast.FunctionDef) and n.name == "desenhar_ui")
        forbidden = {"open", "resize", "urlopen"}
        self.assertFalse(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                             and n.func.attr in forbidden for n in ast.walk(draw)))
        self.assertFalse(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                             and n.func.id == "open" for n in ast.walk(draw)))


class SyncDataTests(unittest.TestCase):
    def test_local_data_and_network_updates_preserve_other_sections(self):
        manager = object.__new__(game_launcher.GameLibraryManager)
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "RAlocal.db"
            db.write_text(json.dumps({"_Favorites_": ["Game"], "user": {"Old": {"score": "1"}}}))
            with patch("urllib.request.urlopen") as network:
                data, _, ok = manager._buscar_dados_retroachievements("user", "", False, folder)
                self.assertTrue(ok)
                self.assertIn("Old", data)
                network.assert_not_called()
                network.return_value.__enter__.return_value.read.return_value = json.dumps([
                    {"Title": "Game", "NumPossibleAchievements": 10, "NumAchieved": 2,
                     "ScoreAchieved": 20, "PossibleScore": 100},
                    {"Title": "Ignored", "NumPossibleAchievements": 0},
                ]).encode()
                data, _, ok = manager._buscar_dados_retroachievements("user", "key", False, folder)
                self.assertTrue(ok)
                self.assertEqual(data["Game"]["score"], "20")
                self.assertNotIn("Ignored", data)
                self.assertEqual(json.loads(db.read_text())["_Favorites_"], ["Game"])
                network.side_effect = OSError("offline")
                fallback, _, ok = manager._buscar_dados_retroachievements("user", "key", False, folder)
                self.assertFalse(ok)
                self.assertEqual(fallback["Game"]["score"], "20")


if __name__ == "__main__":
    unittest.main()
