"""Card reutilizavel: os comandos consultam sempre os dados atuais do slot."""

import customtkinter as ctk
from PIL import Image


class GameCard:
    def __init__(self, parent, manager, tooltip_class):
        self.manager = manager
        self.nome = ""
        self.arquivos = []
        self.db_info = None
        # CTkLabel nao limpa a imagem Tcl ao receber image=None.
        # Uma imagem transparente substitui a referencia antes do redimensionamento.
        self._imagem_vazia = ctk.CTkImage(
            light_image=Image.new("RGBA", (1, 1), (0, 0, 0, 0)),
            size=(1, 1),
        )
        self.frame = ctk.CTkFrame(parent, corner_radius=12, fg_color="#2b2b2b", cursor="hand2")
        self.frame.grid_propagate(False)
        self.capa = ctk.CTkLabel(self.frame, text="", fg_color="#1a1a1a", corner_radius=8, cursor="hand2")
        self.capa.pack(pady=(10, 5), padx=10)
        self.titulo = ctk.CTkLabel(self.frame, text="", font=ctk.CTkFont(size=11, weight="bold"), text_color="white", cursor="hand2")
        self.titulo.pack(pady=(0, 2))
        self.tooltip = tooltip_class(self.titulo, "")
        self.ra = ctk.CTkLabel(self.frame, text="", font=ctk.CTkFont(size=10), text_color="#FFD700")
        self.ra.pack(pady=(0, 2))
        self.botoes = ctk.CTkFrame(self.frame, fg_color="transparent")
        self.botoes.pack(pady=(2, 10))
        self.favorito = ctk.CTkButton(self.botoes, text="⭐", width=28, height=26, fg_color="transparent", border_width=1, hover_color="#444", command=self._favorito)
        self.favorito.pack(side="left", padx=(0, 2))
        self.jogar = ctk.CTkButton(self.botoes, text="▶️ Jogar", width=70, height=26, command=self._jogar)
        self.jogar.pack(side="left", padx=2)
        self.info = ctk.CTkButton(self.botoes, text="ℹ️", width=28, height=26, fg_color="transparent", border_width=1, text_color="white", hover_color="#444", command=self._info)
        self.info.pack(side="left", padx=(2, 0))
        self.novo = ctk.CTkLabel(self.frame, text="✨ NOVO", font=ctk.CTkFont(size=11, weight="bold"), fg_color="#FF4500", text_color="white", corner_radius=6, width=54, height=22)
        for widget in (self.frame, self.capa, self.titulo):
            widget.bind("<Double-Button-1>", self._jogar)

    def _jogar(self, event=None):
        self.manager.selecionar_disco(self.nome, self.arquivos)

    def _favorito(self):
        self.manager.toggle_favorito(self.nome, self.favorito)

    def _info(self):
        self.manager.mostrar_info_jogo(self.nome, self.db_info)

    def update(self, nome, arquivos, db_info, tamanho, largura, novo, favorito, has_pil):
        self.nome, self.arquivos, self.db_info = nome, arquivos, db_info
        self.frame.configure(width=largura, height=tamanho + 140)
        self.capa.configure(image=self._imagem_vazia, text="⏳" if has_pil else "🎮", width=tamanho, height=tamanho, font=ctk.CTkFont(size=20))
        self.titulo.configure(text=nome[:20] + "..." if len(nome) > 20 else nome)
        self.tooltip.hide_tooltip()
        self.tooltip.update_text(nome if len(nome) > 20 else "")
        self.favorito.configure(text_color="#FFD700" if favorito else "gray")
        self.ra.configure(text="🏆 Buscando...", text_color="#FFD700")
        if tamanho >= 120:
            self.ra.pack(before=self.botoes, pady=(0, 2))
        else:
            self.ra.pack_forget()
        if novo:
            self.novo.place(x=15, y=15)
        else:
            self.novo.place_forget()
