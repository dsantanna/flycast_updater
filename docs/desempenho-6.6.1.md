# Desempenho da interface: guia de estudo da versão 6.6.1

As melhorias abaixo reduzem processamento repetido. O resultado na
interface depende do tamanho da biblioteca, do disco e da quantidade de imagens.
Os testes verificam o comportamento; não representam uma medição de FPS ou RAM
da aplicação completa.

## 1. Cache de imagens redimensionadas

Arquivo: `image_cache.py`, classe `ResizedImageCache`.

Antes, retornar a uma página exigia abrir e redimensionar suas capas novamente.
Agora, capas e ícones compartilham um cache de imagens PIL em RGBA. A chave inclui:

```python
key = (path, info.st_mtime_ns, info.st_size, size)
```

O mesmo arquivo em tamanhos diferentes ocupa entradas diferentes. Alterações de
data ou tamanho também geram uma entrada nova. O cache usa `OrderedDict` para
descartar primeiro as imagens usadas há mais tempo:

```python
self._images.move_to_end(key)
_, removed = self._images.popitem(last=False)
```

Os limites são **256 entradas** e **32 MiB de pixels RGBA**. A estimativa de cada
imagem é `largura * altura * 4`. Esse limite vale para os pixels retidos pelo
cache; objetos Python, imagens ainda usadas por widgets e preparações em andamento
também consomem memória. Uma imagem maior que o limite pode ser exibida sem ser
guardada no cache.

Um `Lock` protege consultas e mudanças do cache. A leitura do disco e o
redimensionamento ficam fora dele para permitir carregamentos paralelos. Dois
pedidos simultâneos da mesma imagem podem prepará-la na primeira consulta, mas
somente uma entrada é contabilizada. A remoção não fecha imagens ainda usadas
pela interface.

Em `game_launcher.py`, o worker entrega a imagem PIL a `aplicar_capa()`. O callback
verifica a geração da grade e cria `CTkImage` na thread principal. Isso conserva
a proteção contra resultados de uma visualização antiga.

## 2. Índice dos metadados XML

Arquivo: `dc_gamesdb.py`, funções `_carregar_xml_cache()` e
`localizar_jogo_xml()`.

O cache XML já evitava leituras repetidas. O índice também evita normalizar e
percorrer todos os nomes em cada correspondência exata:

```python
indice.setdefault(nome, (posicao, game))
```

`setdefault` preserva o primeiro jogo quando nomes diferentes resultam na mesma
forma normalizada. Se tanto o nome exibido quanto o nome da ROM coincidirem com
entradas diferentes, vence a menor posição no XML, mantendo a regra anterior.

Quando não há correspondência exata, a busca percorre os nomes já normalizados
na ordem original. Essa busca aproximada continua linear. O índice e os nomes
são renovados junto da estrutura XML quando o arquivo muda. `carregar_xml()`
continua retornando a raiz, preservando sua interface anterior.

## 3. Controle da sincronização do RetroAchievements

Arquivo: `game_launcher.py`, métodos `sincronizar_retroachievements()`,
`_buscar_dados_retroachievements()` e `invalidar_cache_ra()`.

O desenho de cada página solicita os dados, mas essa solicitação só inicia uma
thread quando precisa consultar novamente. O controlador mantém uma tarefa ativa
e guarda a solicitação mais recente. Se o usuário ou o modo mudar durante a
consulta, o resultado é aplicado ao contexto correto; outra conta é consultada
depois que a tarefa ativa termina.

```python
self._ra_sync_cache[chave] = (
    time.monotonic() + (60 if sucesso else 15), dados,
)
```

A chave distingue instalação, usuário e credenciais. Os dados duram **60 segundos**;
uma falha reaproveita o retorno local por **15 segundos** antes da próxima
tentativa. O relógio monotônico evita depender de ajustes no relógio do Windows.
O cache mantém no máximo quatro contextos. Esse cache mantém as credenciais
somente na memória; sua chave não é escrita no log.

Os dados da API já incluem os dois modos, por isso mudar entre Normal e Hardcore
reutiliza a resposta. O fim de uma sessão de jogo, o escaneamento manual e a
atualização da galeria invalidam o cache. Um contador de geração impede que uma
resposta iniciada antes da invalidação volte a preencher o cache com dados antigos.

A thread trabalha com disco e rede. Uma fila entrega o resultado ao callback da
thread principal, que registra mensagens e atualiza os labels. A restrição de
uma tarefa se aplica à sincronização automática da grade; outras telas e módulos
podem fazer suas próprias consultas ao serviço.

## 4. Preparação das imagens da galeria

Arquivo: `game_launcher.py`, método `_preparar_icones_conquistas()` e função
interna `desenhar_ui()` em `exibir_janela_conquistas()`.

Após os downloads, o worker abre e redimensiona os ícones usando o mesmo cache:

```python
icones[nome] = self._cache_imagens.get(
    os.path.join(pasta, nome), (64, 64)
)
```

A galeria recebe um dicionário de imagens prontas. Sua função de desenho não abre
arquivos, não redimensiona imagens e não acessa a rede. Ela cria os widgets e os
objetos `CTkImage`; ícones indisponíveis usam o símbolo de troféu.

As referências visuais são guardadas na própria janela, em
`win_ra._imagens_conquistas`, em vez de acumuladas numa lista global do gerenciador.
O modo Hardcore e o tema são capturados antes de iniciar o worker. Os callbacks
de status e de desenho verificam se a janela ainda existe.

## 5. Sinopses locais primeiro, tradução depois

Arquivos: `synopsis_loader.py`, `dc_gamesdb.py`, `bigpicture.py` e
`game_launcher.py`.

As telas solicitam os metadados com `traduzir_sinopse=False`. Isso mantém a busca
local e evita acesso ao tradutor na thread principal. O texto original aparece
imediatamente; a tradução é solicitada depois:

```python
self.solicitar_sinopse(top, txt_desc, sinopse_texto, idioma)
```

`SynopsisLoader` usa até dois workers e devolve o resultado por um callback
consultado pelo `after()`. A chave do cache é `(texto, idioma)`, com até 128
entradas. Traduções diferentes do original duram uma hora; quando o tradutor
devolve o original, a entrada dura 15 segundos para permitir uma nova tentativa.

Cada janela tem sua própria solicitação. Ao trocar de jogo no Big Picture, o
pedido anterior é cancelado. Um resultado atrasado não substitui a descrição do
jogo atual. Fechar a janela impede a entrega; fechar a aplicação cancela tarefas
pendentes. Requisições HTTP já iniciadas dependem de seu timeout, e a sinalização
de cancelamento é verificada antes de traduzir o próximo bloco do texto.

## 6. Cards e paginação reutilizáveis

Arquivo: `game_card.py`, classe `GameCard`; integração em `escanear_jogos()`.

A grade mantém slots de widgets suficientes para uma página: atualmente até 20.
Os slots são ocultados com `grid_remove()` e atualizados na próxima visualização:

```python
if i >= len(self._cards):
    self._cards.append(GameCard(parent, self, ToolTip))
slot = self._cards[i]
slot.update(nome, arquivos, db_info, tamanho, largura, novo, favorito, has_pil)
```

Isso evita reconstruir frames, labels e botões a cada busca ou troca de página.
Os comandos consultam `self.nome`, `self.arquivos` e `self.db_info` do próprio
card, em vez de capturar o jogo antigo em uma função anônima. A paginação também
é criada uma única vez. Slots que sobram na última página ficam ocultos.

A geração da grade continua protegendo os callbacks de capas. Embora um widget
seja reaproveitado para outro jogo, uma imagem da geração anterior não pode ser
aplicada nele. Os ícones de favorito, pontuação, tooltip, selo de jogo novo e
visibilidade conforme o zoom são atualizados em cada uso.

### Correção de referências de imagem na paginação

`CTkLabel.configure(image=None)` não limpa a imagem do label Tcl em algumas
versões do CustomTkinter. A referência Python pode ser liberada enquanto o label
continua apontando para `pyimage...`; o próximo redesenho falha com `TclError`.

Cada card mantém uma imagem transparente de 1 × 1 pixel. Ao trocar de jogo, ela
substitui a capa anterior pela API pública, antes de redimensionar o widget:

```python
self.capa.configure(image=self._imagem_vazia, text="⏳", width=tamanho, height=tamanho)
```

Isso preserva uma referência Tcl válida sem recriar o card. Os testes de regressão
em `tests/test_card_images_tk.py` carregam capas reais e verificam trocas de página,
zoom, ausência de capa e mudança de aparência em uma janela oculta. Esses testes
rodam no Windows; em outros sistemas, podem ser ativados com `FLYCAST_TK_TESTS=1`
quando houver um display Tk disponível.

## 7. Cache JSON e agrupamento da biblioteca

Arquivo: `data_cache.py`; método `obter_biblioteca()` de `game_launcher.py`.

O cache guarda até oito arquivos JSON, com assinatura formada por caminho real,
data de modificação e tamanho. Arquivos ausentes ou inválidos devolvem o valor
padrão e não impedem a recuperação quando forem corrigidos.

```python
ra_db = self.ler_json(db_ra_path, {})
```

Cada leitura entrega uma cópia independente: um `setdefault()` ou uma alteração
local não modifica o objeto compartilhado pelo cache. Isso preserva os fluxos
que precisam gravar os dados posteriormente. O cache não substitui um mecanismo
de escrita transacional e seu limite por arquivo não é um teto de bytes de RAM.

O agrupamento de discos e os nomes ordenados são reutilizados enquanto a lista
de ROMs e a assinatura do JSON de capas permanecerem iguais. Uma nova varredura
ou uma alteração no JSON reconstrói o resultado. Favoritos, progresso e filtros
continuam sendo aplicados sobre os dados atuais.

## 8. Orçamento da fila da interface

Arquivo: `ui_tasks.py`, função `drain_ui_queue()`; integração em `launcher.py`.

```python
pendente = drain_ui_queue(self.fila_interface, self._after_original)
self._after_original(5 if pendente else 50, processar_fila)
```

A entrega para o agendador respeita a ordem da fila e para após 40 tarefas ou
8 ms. Se sobrarem tarefas, a próxima rodada ocorre após 5 ms; caso contrário,
após 50 ms. O limite se refere à entrega/agendamento, e não interrompe um callback
que já esteja executando. Por isso, tarefas maiores também precisam ser divididas.

## 9. Galeria de conquistas em pequenos lotes

A função de desenho cria o resumo e o contêiner. Depois, `renderizar_conquistas()`
cria até cinco linhas e agenda a continuação:

```python
limite = min(estado["indice"] + 5, len(lista_achs))
for ach in lista_achs[estado["indice"]:limite]:
    # Criação da linha e dos seus widgets.
    ...
estado["indice"] = limite
if limite < len(lista_achs):
    self.app.after(5, renderizar_conquistas)
```

A janela é verificada antes de cada lote. Fechá-la impede que os lotes restantes
criem widgets destruídos. A ordem das conquistas e os totais permanecem iguais;
abrir e redimensionar as imagens continua sendo trabalho do worker.

## Como verificar

Na pasta do projeto:

```powershell
python -B -m unittest discover -s tests -v
```

Os testes usam XML e imagens temporários, respostas de rede simuladas e uma fila
de callbacks controlada. Verificam reutilização, invalidação, limites, nomes
duplicados, troca de usuário e modo, expiração e falhas. Nenhuma janela é aberta
e nenhuma requisição externa é necessária.

Para comparar a experiência real, navegue entre duas páginas, alterne filtros e
zoom e abra a galeria duas vezes. A primeira consulta prepara os dados; as
seguintes aproveitam o cache enquanto as entradas forem válidas.

A segunda rodada também foi conferida com widgets Tk reais em uma janela oculta:
reutilização entre páginas, comandos apontando para o jogo atual, zoom e troca
entre mensagens de biblioteca vazia e a grade. Essa verificação não reproduz uma
sessão completa com controles, vídeo, rede e emulação.
