# 🌀 Flycast Updater 6.6.1 — Big Blue

Gerenciador para o Flycast no Windows, com atualização do emulador, biblioteca de
jogos, integração com RetroAchievements, configuração de controles e ferramentas
de saves. Desenvolvido por **DaniboySan, Geminix e Link-GPT**.

## Novidades da versão 6.6.1

A versão 6.6.1 corrige o erro de referência de imagem ao trocar páginas ou zoom,
mantendo as melhorias de desempenho introduzidas na versão 6.6.

Esta versão concentra melhorias de desempenho da interface e correções no fluxo
de atualização. Consulte o [changelog completo](changelog.txt) e o
[guia de estudo com código e explicações](docs/desempenho-6.6.1.md).

- **Busca com espera de 300 ms:** evita refazer a grade a cada tecla e retorna à
  primeira página dos resultados.
- **Leitura de ROMs em segundo plano:** a interface mostra o carregamento enquanto
  as pastas são percorridas. A lista fica em memória para buscas, filtros e zoom.
- **Cards reutilizáveis:** os widgets da página e a paginação são reaproveitados;
  seus dados e comandos são atualizados para o jogo atual.
  A limpeza das capas usa uma imagem transparente persistente para evitar erros
  de referência Tcl durante a troca de página ou zoom.
- **Capas e ícones em cache:** até 256 imagens redimensionadas, limitadas a 32 MiB
  de pixels retidos pelo cache. O consumo total da aplicação inclui outros objetos.
- **Metadados em memória:** XML com índice por nome normalizado, cache de até oito
  arquivos JSON e reaproveitamento do agrupamento dos discos.
- **Sinopses sem espera de rede na interface:** Big Picture e detalhes mostram o
  texto local primeiro. A tradução chega em segundo plano, com cache por idioma
  e proteção contra resultados de um jogo selecionado anteriormente.
- **RetroAchievements com consultas controladas:** uma sincronização automática
  da grade por vez; dados recentes são reaproveitados por 60 segundos, com nova
  tentativa após 15 segundos em caso de falha.
- **Galeria de conquistas em lotes:** ícones são preparados em segundo plano e os
  widgets são desenhados em grupos de cinco, permitindo processar outros eventos.
- **Fila da interface com limite por rodada:** entrega até 40 tarefas ou usa até
  8 ms para agendá-las, mantendo o restante para a próxima rodada.
- **Atualizações com diagnóstico de falha:** erros de pacote, download ou extração
  não são anunciados como sucesso. O rollback invalida o registro de versão.

Os caches são locais e temporários. XML, JSON e imagens são recarregados quando
seus arquivos mudam de caminho, data de modificação ou tamanho. Para detectar ROMs
adicionadas ou removidas externamente, use o botão de escanear a biblioteca.
O ganho percebido varia com o tamanho do acervo, o disco e as imagens utilizadas.

## Recursos

- Atualização das branches estável e DEV do Flycast, com backup e rollback do executável.
- Biblioteca com capas, agrupamento de discos, favoritos, filtros, busca e zoom.
- Modo Big Picture com navegação por teclado e controle, capas e vídeos de apresentação.
- RetroAchievements, progresso de conquistas, pontuação e notificações.
- Configuração e mapeamento de controles, perfis locais e ferramentas de hardware.
- Gerenciamento de VMU, saves, save states e configurações por jogo.
- Sincronização de saves com pastas locais do Google Drive ou OneDrive.
- Instalação de texturas, ferramentas CHD, netplay e integração com Discord/OBS.
- Temas, idiomas, manuais, anotações por jogo e opções de áudio.

## Usar o executável

1. Abra a página de [Releases](https://github.com/dsantanna/flycast_updater/releases).
2. Baixe o executável disponibilizado e execute-o no Windows.
3. Configure a pasta do Flycast e as pastas de jogos no assistente/interface.
4. Para conquistas, configure seu usuário e Web API Key do RetroAchievements.

A versão 6.6.1 descrita aqui corresponde ao código do repositório. A disponibilidade
no executável depende da compilação e publicação da release.

## Executar pelo código-fonte

Use Python com Tkinter. O workflow de build do repositório utiliza Python 3.11.
Na pasta do projeto, em PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install customtkinter pillow pygame-ce pypresence opencv-python-headless
.\venv\Scripts\python.exe launcher.py
```

`launcher.py` na raiz é a entrada principal. As pastas `Windows/` e `Linux/`
contêm implementações separadas; as melhorias de interface descritas nesta versão
estão nos módulos da raiz.

## Linha de comando

Os parâmetros abaixo também podem ser usados com o executável:

| Parâmetro | Ação |
| --- | --- |
| `-nogui` | Executa o fluxo em modo texto. |
| `-dev` | Seleciona a branch de desenvolvimento. |
| `-master` | Seleciona a versão estável. |
| `-rollback` | Restaura o backup do executável. |
| `-backup` | Executa a rotina de backup em nuvem configurada. |
| `-silent` | Executa o fluxo em segundo plano. |
| `-reset` | Refaz a configuração inicial. |
| `--help` | Mostra a ajuda disponível. |

Exemplo:

```powershell
.\venv\Scripts\python.exe launcher.py -nogui -dev
```

## Testes e compilação

A suíte usa dados temporários e respostas de rede simuladas, sem exibir janelas.
No Windows, inclui testes com capas reais em uma janela Tk oculta:

```powershell
.\venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Ela cobre cache de imagens e arquivos, índice XML, consultas RA, tradução em
segundo plano, reaproveitamento de cards, fila de eventos e conquistas em lotes.
Os testes verificam comportamento; não são um benchmark de FPS ou de RAM.

Para compilar usando a configuração existente:

```powershell
.\venv\Scripts\python.exe -m pip install pyinstaller
.\venv\Scripts\python.exe -m PyInstaller FlycastUpdater.spec
```

O resultado é gerado em `dist/FlycastUpdater.exe`. O repositório também contém
um workflow de build Windows em `.github/workflows/`.

## Organização do código

| Arquivo | Responsabilidade |
| --- | --- |
| `launcher.py` | Janela principal e integração dos módulos. |
| `update_flycast.py` | Download, extração, backup e rollback do Flycast. |
| `game_launcher.py` | Biblioteca, filtros, carregamento e detalhes dos jogos. |
| `game_card.py` | Widgets reutilizáveis dos cards. |
| `image_cache.py` | Cache limitado de imagens PIL redimensionadas. |
| `data_cache.py` | Cache JSON com invalidação e cópias para os leitores. |
| `dc_gamesdb.py` | Metadados XML, índice e tradução de textos. |
| `synopsis_loader.py` | Traduções assíncronas com cache e cancelamento. |
| `ui_tasks.py` | Entrega limitada de tarefas ao loop da interface. |
| `bigpicture.py` | Interface de navegação em tela cheia. |

## Créditos e arquivos de jogos

O Flycast Updater é um projeto independente. O núcleo de emulação pertence aos
[desenvolvedores do Flycast](https://github.com/flyinghead/flycast).

Nenhuma BIOS, firmware ou ROM/ISO é fornecida pelo projeto. Cada usuário deve
configurar seus próprios arquivos. As integrações de metadados, conquistas,
capas e tradução dependem da disponibilidade dos serviços utilizados.
