"""Regressoes para sinopses assincronas, cards, JSON, fila e galeria em lotes."""

import ast
from collections import OrderedDict
from concurrent.futures import wait
import json
import os
from pathlib import Path
import queue
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import data_cache
import dc_gamesdb
import game_card
import game_launcher
from synopsis_loader import SynopsisLoader
from ui_tasks import drain_ui_queue


class Widget:
    def __init__(self, parent=None, **options):
        self.parent, self.options = parent, options
        self.children, self.exists, self.visible = [], True, False
        if parent is not None:
            parent.children.append(self)

    def configure(self, **options):
        self.options.update(options)

    def cget(self, name):
        return self.options.get(name)

    def winfo_children(self):
        return [child for child in self.children if child.exists]

    def winfo_exists(self):
        return self.exists

    def destroy(self):
        self.exists = False

    def grid(self, **options):
        self.visible = True

    def grid_remove(self):
        self.visible = False

    def pack(self, **options):
        self.visible = True

    def pack_forget(self):
        self.visible = False

    place = pack
    place_forget = pack_forget

    def bind(self, *args, **kwargs):
        pass

    def grid_propagate(self, value):
        pass

    def set(self, value):
        self.value = value


FAKE_CTK = SimpleNamespace(
    CTkFrame=Widget, CTkLabel=Widget, CTkButton=Widget,
    CTkScrollableFrame=Widget, CTkProgressBar=Widget,
    CTkFont=lambda **kwargs: kwargs,
    CTkImage=lambda **kwargs: kwargs,
    BooleanVar=lambda **kwargs: SimpleNamespace(get=lambda: 0),
)


class JsonCacheTests(unittest.TestCase):
    def test_reuse_copy_invalidation_and_recovery(self):
        cache = data_cache.JsonFileCache()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data.json"
            path.write_text('{"values": [1]}')
            with patch("data_cache.json.load", wraps=json.load) as load:
                first = cache.load(path, {})
                first['values'].append(2)
                self.assertEqual(cache.load(path, {}), {'values': [1]})
                self.assertEqual(load.call_count, 1)
                before = path.stat()
                path.write_text('{"values": [3]}')
                os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns + 2000000000))
                self.assertEqual(cache.load(path, {}), {'values': [3]})
                self.assertEqual(load.call_count, 2)
            path.write_text('invalid')
            self.assertEqual(cache.load(path, {}), {})
            path.write_text('{"recovered": true}')
            self.assertEqual(cache.load(path, {}), {'recovered': True})
            path.unlink()
            self.assertEqual(cache.load(path, []), [])

    def test_lru_file_limit(self):
        cache = data_cache.JsonFileCache(max_entries=2)
        with tempfile.TemporaryDirectory() as folder:
            for i in range(4):
                path = Path(folder) / f'{i}.json'
                path.write_text('{}')
                cache.load(path)
            self.assertEqual(len(cache._entries), 2)


class QueueBudgetTests(unittest.TestCase):
    def test_count_limit_fifo_and_delay(self):
        tasks = queue.Queue()
        callback = Mock()
        for i in range(10):
            tasks.put((i, callback, (i,)))
        schedule = Mock()
        self.assertTrue(drain_ui_queue(tasks, schedule, max_tasks=3, clock=lambda: 0))
        self.assertEqual(schedule.call_count, 3)
        self.assertEqual([call.args[0] for call in schedule.call_args_list], [0, 1, 2])
        self.assertEqual(tasks.qsize(), 7)

    def test_time_limit_and_empty_queue(self):
        tasks = queue.Queue()
        tasks.put((0, Mock(), ()))
        tasks.put((0, Mock(), ()))
        ticks = iter([0, 0.001, 0.009])
        schedule = Mock()
        self.assertTrue(drain_ui_queue(tasks, schedule, budget_ms=8, clock=lambda: next(ticks)))
        self.assertEqual(schedule.call_count, 1)
        self.assertFalse(drain_ui_queue(tasks, schedule, clock=lambda: 0))


class SynopsisTests(unittest.TestCase):
    def setUp(self):
        self.pending = queue.Queue()
        self.main = threading.get_ident()
        def after(ms, callback):
            self.assertEqual(threading.get_ident(), self.main)
            self.pending.put(callback)
        self.loader = SynopsisLoader(SimpleNamespace(after=after))
        self.addCleanup(self.loader.close)
        self.owner = Widget()
        self.callback = Mock(side_effect=lambda text: self.assertEqual(threading.get_ident(), self.main))

    def drain(self):
        futures = [entry[0] for entry in self.loader._requests.values()]
        _, pending = wait(futures, timeout=5)
        self.assertFalse(pending)
        for _ in range(20):
            try:
                callback = self.pending.get_nowait()
            except queue.Empty:
                return
            callback()
        self.fail('Polling nao terminou')

    def test_translation_background_and_language_cache(self):
        def translate(text, language, cancelar):
            self.assertNotEqual(threading.get_ident(), self.main)
            return language + ':' + text
        with patch('synopsis_loader.dc_gamesdb.traduzir_texto', side_effect=translate) as call:
            self.loader.request(self.owner, 'Story', 'pt', self.callback)
            self.drain()
            self.callback.assert_called_with('pt:Story')
            self.loader.request(self.owner, 'Story', 'pt', self.callback)
            self.drain()
            self.assertEqual(call.call_count, 1)
            self.loader.request(self.owner, 'Story', 'es', self.callback)
            self.drain()
            self.assertEqual(call.call_count, 2)

    def test_old_selection_is_cancelled(self):
        started, release = threading.Event(), threading.Event()
        def translate(text, language, cancelar):
            if text == 'Old':
                started.set()
                release.wait(3)
            return text + '-translated'
        with patch('synopsis_loader.dc_gamesdb.traduzir_texto', side_effect=translate):
            self.loader.request(self.owner, 'Old', 'pt', self.callback)
            self.assertTrue(started.wait(3))
            self.loader.request(self.owner, 'New', 'pt', self.callback)
            release.set()
            self.drain()
        self.callback.assert_called_once_with('New-translated')

    def test_failure_closed_window_and_english(self):
        with patch('synopsis_loader.dc_gamesdb.traduzir_texto', side_effect=OSError('offline')) as translate:
            self.loader.request(self.owner, 'Story', 'en', self.callback)
            translate.assert_not_called()
            self.loader.request(self.owner, 'Story', 'pt', self.callback)
            self.drain()
            self.callback.assert_called_once_with('Story')
            self.callback.reset_mock()
            self.loader.request(self.owner, 'Other', 'pt', self.callback)
            self.owner.destroy()
            self.drain()
            self.callback.assert_not_called()

    def test_local_metadata_does_not_translate(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'DC-game.xml'
            path.write_text('<datafile><game name="Game"><story>Local story.</story></game></datafile>')
            with patch.object(dc_gamesdb, 'traduzir_texto') as translate:
                meta = dc_gamesdb.buscar_metadados('Game', 'game.gdi', folder, traduzir_sinopse=False)
                self.assertEqual(meta['story'], 'Local story.')
                translate.assert_not_called()


class GridReuseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.patchers = [patch.object(game_launcher, 'ctk', FAKE_CTK),
                         patch.object(game_card, 'ctk', FAKE_CTK),
                         patch.object(game_launcher, 'HAS_PIL', False)]
        for patcher in self.patchers:
            patcher.start()
            self.addCleanup(patcher.stop)
        self.callbacks = queue.Queue()
        root = self.temp.name
        manager = object.__new__(game_launcher.GameLibraryManager)
        manager.app = SimpleNamespace(
            frame_grid_games=Widget(), entry_ra_user=SimpleNamespace(get=lambda: 'user'),
            entry_path=SimpleNamespace(get=lambda: root), config_atual={},
            switch_hardcore=SimpleNamespace(get=lambda: 0), rom_paths_list=[root],
            winfo_screenwidth=lambda: 1280, after=lambda ms, fn, *args: self.callbacks.put(lambda: fn(*args)),
            _=lambda key, default='': default,
        )
        manager._cards, manager._paginacao = [], None
        manager._biblioteca_roms = manager._biblioteca_chave = manager._biblioteca_dados = None
        manager._geracao_grade, manager._executor_imagens = 0, None
        manager.pagina_atual, manager.jogos_por_pagina, manager.tamanho_capa = 0, 20, 150
        manager.sincronizar_retroachievements = Mock()
        manager.invalidar_cache_ra = Mock()
        manager.selecionar_disco = Mock()
        manager.mostrar_info_jogo = Mock()
        manager.arcade_manager = SimpleNamespace(is_arcade_rom=lambda name: False)
        self.roms = [(f'Game {i:02d}.gdi', root) for i in range(41)]
        manager.obter_roms = Mock(return_value=self.roms)
        self.manager = manager
        self.addCleanup(lambda: manager._executor_imagens.shutdown(wait=False, cancel_futures=True) if manager._executor_imagens else None)

    def drain(self):
        for _ in range(30):
            try:
                callback = self.callbacks.get_nowait()
            except queue.Empty:
                return
            callback()
        self.fail('Renderizacao nao terminou')

    def test_pages_reuse_widgets_and_commands_use_new_game(self):
        m = self.manager
        m.escanear_jogos()
        self.drain()
        frames = [card.frame for card in m._cards]
        pagination = m._paginacao
        self.assertEqual(len(frames), 20)
        m.mudar_pagina(1)
        self.drain()
        self.assertEqual([card.frame for card in m._cards], frames)
        self.assertIs(m._paginacao, pagination)
        m._cards[0]._jogar()
        self.assertEqual(m.selecionar_disco.call_args.args[0], 'Game 20')
        m._cards[0]._info()
        self.assertEqual(m.mostrar_info_jogo.call_args.args[0], 'Game 20')
        m.mudar_pagina(1)
        self.drain()
        self.assertEqual(sum(card.frame.visible for card in m._cards), 1)
        self.assertTrue(all(card.frame.exists for card in m._cards))
        self.assertEqual(m._btn_pagina_proxima.cget('state'), 'disabled')

    def test_interrupted_render_and_zoom_keep_bounded_pool(self):
        m = self.manager
        m.escanear_jogos()
        m.pagina_atual = 1
        m.tamanho_capa = 100
        m.escanear_jogos()
        self.drain()
        self.assertEqual(len(m._cards), 20)
        self.assertTrue(all(card.nome.startswith('Game ') for card in m._cards))
        self.assertFalse(m._cards[0].ra.visible)
        m.tamanho_capa = 200
        m.escanear_jogos()
        self.drain()
        self.assertTrue(m._cards[0].ra.visible)
        self.assertEqual(m._cards[0].capa.cget('width'), 200)

    def test_grouping_cache_and_metadata_invalidation(self):
        m = self.manager
        first = m.obter_biblioteca(self.temp.name, self.roms)
        self.assertIs(m.obter_biblioteca(self.temp.name, self.roms), first)
        path = Path(self.temp.name) / 'data' / 'boxart' / 'flycast-gamedb.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps([{'file_name': 'Game 00.gdi', 'name': 'Renamed'}]))
        updated = m.obter_biblioteca(self.temp.name, self.roms)
        self.assertIn('Renamed', updated[1])
        self.assertNotIn('Game 00', updated[1])
        self.assertIsNot(m.obter_biblioteca(self.temp.name, list(self.roms)), updated)

    def test_unexpected_json_type_keeps_filename_grouping(self):
        path = Path(self.temp.name) / 'data' / 'boxart' / 'flycast-gamedb.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('null')
        data, groups, _ = self.manager.obter_biblioteca(self.temp.name, self.roms)
        self.assertEqual(data, {})
        self.assertIn('Game 00', groups)


class GalleryBatchTests(unittest.TestCase):
    def render(self):
        tree = ast.parse(Path(game_launcher.__file__).read_bytes())
        gallery = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'exibir_janela_conquistas')
        worker = next(n for n in gallery.body if isinstance(n, ast.FunctionDef) and n.name == 'rotina_carregamento')
        draw = next(n for n in worker.body if isinstance(n, ast.FunctionDef) and n.name == 'desenhar_ui')
        pending = queue.Queue()
        window = Widget()
        window._imagens_conquistas = []
        ns = dict(win_ra=window, lbl_status=Widget(), ctk=FAKE_CTK, cor_primaria='blue',
                  icones={}, lista_achs=[{'Title': str(i), 'Points': 1} for i in range(12)],
                  self=SimpleNamespace(app=SimpleNamespace(after=lambda ms, fn: pending.put(fn))))
        exec(compile(ast.Module(body=[draw], type_ignores=[]), 'gallery_batch_test', 'exec'), ns)
        ns['desenhar_ui']()
        scroll = window.children[-1]
        return window, scroll, pending

    def test_five_rows_per_callback(self):
        window, scroll, pending = self.render()
        self.assertEqual(len(scroll.children), 5)
        pending.get_nowait()()
        self.assertEqual(len(scroll.children), 10)
        pending.get_nowait()()
        self.assertEqual(len(scroll.children), 12)
        self.assertTrue(pending.empty())

    def test_close_stops_remaining_batches(self):
        window, scroll, pending = self.render()
        window.destroy()
        pending.get_nowait()()
        self.assertEqual(len(scroll.children), 5)
        self.assertTrue(pending.empty())


if __name__ == '__main__':
    unittest.main()
