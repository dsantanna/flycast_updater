"""Regressao de referencias Tcl com capas reais, em uma janela Tk oculta."""

import gc
import os
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

import customtkinter as ctk
from PIL import Image

from game_card import GameCard


@unittest.skipUnless(os.name == "nt" or os.environ.get("FLYCAST_TK_TESTS") == "1",
                     "Requer ambiente Tk; use FLYCAST_TK_TESTS=1 quando houver display.")
class CardImageTkTests(unittest.TestCase):
    def setUp(self):
        self.root = ctk.CTk()
        self.root.withdraw()
        self.addCleanup(self.cleanup_root)
        self.parent = ctk.CTkFrame(self.root)
        self.card = GameCard(
            self.parent, SimpleNamespace(),
            lambda *args: SimpleNamespace(hide_tooltip=Mock(), update_text=Mock()),
        )

    def cleanup_root(self):
        # Os timers do CustomTkinter nao devem sobreviver ao interpretador do teste.
        for timer in self.root.tk.call("after", "info"):
            self.root.after_cancel(timer)
        self.root.destroy()
        self.card = None
        self.parent = None
        self.root = None
        gc.collect()

    def apply_cover(self, color):
        # O label e a unica referencia persistente, como no carregador da grade.
        self.card.capa.configure(
            image=ctk.CTkImage(light_image=Image.new("RGB", (150, 150), color), size=(150, 150)),
            text="",
        )
        self.root.update_idletasks()

    def assert_valid_tcl_image(self):
        name = self.card.capa._label.cget("image")
        self.assertIn(name, self.root.tk.call("image", "names"))

    def test_cover_to_next_page_keeps_valid_image(self):
        self.apply_cover("red")
        self.card.update("Next", ["next.gdi"], None, 150, 170, False, False, True)
        gc.collect()
        self.root.update_idletasks()
        self.assert_valid_tcl_image()
        self.assertIs(self.card.capa.cget("image"), self.card._imagem_vazia)

    def test_repeated_page_and_zoom_changes_with_loaded_covers(self):
        for i, size in enumerate((100, 150, 200, 250, 100, 200)):
            self.apply_cover("red" if i % 2 else "blue")
            self.card.update(f"Game {i}", [f"{i}.gdi"], None, size, size + 20, False, False, True)
            gc.collect()
            self.root.update_idletasks()
            self.assert_valid_tcl_image()
            self.assertEqual(self.card.capa.cget("width"), size)

    def test_missing_cover_after_loaded_cover_and_appearance_change(self):
        previous_mode = ctk.get_appearance_mode()
        self.addCleanup(lambda: ctk.set_appearance_mode(previous_mode))
        self.apply_cover("green")
        self.card.update("Missing", ["missing.gdi"], None, 150, 170, False, False, False)
        for mode in ("Light", "Dark"):
            ctk.set_appearance_mode(mode)
            gc.collect()
            self.root.update_idletasks()
            self.assert_valid_tcl_image()
        self.assertEqual(self.card.capa.cget("text"), "🎮")


if __name__ == "__main__":
    unittest.main()
