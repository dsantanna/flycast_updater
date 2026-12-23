🌀 Flycast Updater (v6.5 - Big Blue) - Windows

🔥 DEV UPDATER HOTFIX & HARDWARE UI UPDATE (v6.5.1)
A versão 6.5.1 traz uma correção crítica no motor de atualização da branch DEV, que agora detecta automaticamente os servidores S3/R2 ativos a partir do flycast-builds e localiza os pacotes de Windows de forma resiliente. Além disso, consolida a blindagem da interface com a Fila Segura de Threads (Anti-Crash), a nova Aba de Hardware dividida em sub-abas dedicadas e o Arsenal Offline de Controles.

O Flycast Updater transcendeu completamente sua função original de atualizador. Hoje ele atua como a suíte definitiva de gerenciamento, integração em nuvem e interface gráfica avançada para elevar a sua experiência de emulação no Flycast (Sega Dreamcast / Naomi / Atomiswave) no Windows a um patamar profissional.

🛠️ Novidades da Versão 6.5.1 (Hotfixes & Funcionalidades)

Motor DEV Dinâmico (update_flycast.py): Descoberta automática dos buckets oficiais a partir do flyinghead.github.io/flycast-builds/ com listagem S3 XML e fallback inteligente, eliminando erros de localização das compilações diárias.

Fila Segura de Threads (Anti-Crash): O núcleo da interface foi blindado. Processamentos pesados do Scraper em massa não causam mais o congelamento da interface (RuntimeError), garantindo renderizações suaves na grade de jogos.

Aba de Hardware Redesenhada: A aba de Controles foi cirurgicamente fatiada em sub-abas dedicadas: "Config de Controles", "Mapear Controles" e "Ferramentas de Hardware", proporcionando um fluxo de setup profissional.

Arsenal Offline de Controles & Radar 8BitDo: Injete mapas perfeitos de joystick (PS4/PS5, Xbox, Switch, 8BitDo) com 1 clique, armazenados localmente para funcionar 100% sem internet, além de contar com o radar de firmware da 8BitDo.

Smart Playlists (Categorias Táticas): Controle total do seu acervo. Cruze dados oficiais extraídos do DC-gamedb.xml para filtrar instantaneamente a grade de jogos por Produtora (SEGA, Capcom, SNK), Gêneros ou pelo seu desempenho de platinas no RetroAchievements.

Caçador de Artes Massivo (Scraper): Ferramenta multithread injetada na interface que se conecta aos servidores na nuvem do Libretro para baixar automaticamente Boxarts, Logos de título e Snaps faltantes em lote.

🔥 THE ULTIMATE LIBRARY & SCRAPER UPDATE (v6.4.1)
A versão 6.5 eleva a organização, estética e estabilidade da sua coleção no Big Blue ao nível máximo! A introdução das Smart Playlists (Filtros Táticos) permite um refinamento dinâmico da biblioteca por Produtora, Gênero e Status do RetroAchievements. Aliado a isso, o novo Scraper Massivo em Nuvem varre todo o seu HD e faz o download automático de Capas, Logos e Snaps em lote utilizando o CDN oficial, poupando horas de trabalho manual. Nesta versão de hotfix (6.4.1), blindamos o motor principal com uma Fila de Threads segura (anti-crash) e redesenhamos completamente o Módulo de Hardware para separar o setup dos seus controles de forma cirúrgica.

O Flycast Updater transcendeu completamente sua função original de atualizador. Hoje ele atua como a suíte definitiva de gerenciamento, integração em nuvem e interface gráfica avançada para elevar a sua experiência de emulação no Flycast (Sega Dreamcast / Naomi / Atomiswave) no Windows a um patamar profissional.

🛠️ Novidades da Versão 6.5 (Hotfixes & Funcionalidades)

Fila Segura de Threads (Anti-Crash): O núcleo da interface foi blindado. Processamentos pesados do Scraper em massa não causam mais o congelamento da interface (RuntimeError), garantindo renderizações suaves na grade de jogos.

Aba de Hardware Redesenhada: A aba de Controles foi cirurgicamente fatiada em sub-abas dedicadas: "Configuração", "Mapeamento" e "Ferramentas", proporcionando um fluxo de setup profissional.

Arsenal Offline de Controles: Volte a injetar mapas perfeitos de joystick (PS4, Xbox, Switch, 8BitDo) com 1 clique, armazenados localmente para funcionar 100% sem internet.

Smart Playlists (Categorias Táticas): Controle total do seu acervo. Cruze dados oficiais extraídos do DC-gamedb.xml para filtrar instantaneamente a grade de jogos por Produtora (SEGA, Capcom, SNK), Gêneros ou pelo seu desempenho de platinas no RetroAchievements.

Caçador de Artes Massivo (Scraper): Uma nova ferramenta multithread injetada na interface que se conecta aos servidores na nuvem do Libretro. Com um único clique, ele varre a sua pasta de ROMs e faz o download automático de Boxarts, Logos de título e Vídeos Snaps faltantes para todos os seus jogos de forma simultânea.

🎬 Funcionalidades Herdadas (Big Blue Core)

Mapeador Visual de Controles: Configure o seu hardware como se estivesse em um console moderno. O assistente visual solicita os botões na tela em tempo real e gera automaticamente o arquivo de configuração (.cfg) nativo do Flycast.

Gerenciador de Texturas HD (Remasterizador): Uma área de "Dropzone" virtual interativa. Basta apontar o pacote .zip de texturas em alta resolução que o Big Blue faz a extração e a alocação de forma segura e em segundo plano.

Escudo Anti-Crash (Big Picture): Novo sistema de tolerância a falhas. Se a sua unidade de armazenamento de ROMs estiver desconectada ou vazia, o sistema dialoga com você prevenindo o fechamento repentino e auxiliando no re-mapeamento.

Nova Aba de Ferramentas (CHD Compressor): Comprima suas imagens pesadas .GDI ou .CUE para o formato ultraleve .CHD (ou reverta o processo) diretamente pela interface do aplicativo.

Gerenciamento Portátil do CHDMAN: Instalação automática do utilitário chdman.exe na pasta interna /tools/, acompanhado de um painel de Semáforo Visual que indica o status de prontidão da ferramenta.

Modo Big Picture (Interface de TV Fullscreen): Uma experiência cinematográfica imersiva em tela cheia que cobre a área de trabalho, permitindo navegação fluida por teclado e controle pelas capas dos jogos, com reprodução automática e dinâmica de Video Snaps (video_snaps.py).

Galeria de Conquistas do RetroAchievements (Vitrine Gold): Tela interativa avançada de conquistas detalhadas por jogo, exibindo insígnias originais (com cache local e suporte a ícones de bloqueado/desbloqueado), barra de progresso global em tempo real e carimbo de data/hora dos troféus obtidos.

Overlay Animado de Troféus (PlayStation/Xbox Style): Rastreador assíncrono avançado que monitora as sessões de jogo e dispara um popup holográfico e sonorizado na tela sempre que você desbloqueia um troféu, com total suporte a múltiplos monitores.

Gestão Consolidada de Controles e VMU: Unificação total das abas de mapeamento e portas virtuais em um painel fluido com rolagem automática (Autofit), detecção dinâmica de dispositivos físicos (via devices.py) e seletor RGB de cor personalizado para a mira da pistola de luz.

Sincronização de Saves Sob Demanda (One-Click Sync): Esqueça a espera pelo fechamento do emulador! Clique no status da Nuvem para forçar instantaneamente o backup de todo o seu progresso de VMU direto para o Google Drive ou OneDrive.

Rádio Ambiente Modular (radio_flycast.py) & Leitor ID3: Motor de áudio totalmente refatorado em módulo independente. O Mini-Player e o Big Picture extraem metadados ID3 reais (títulos das faixas MP3) direto dos arquivos de áudio, exibindo a faixa atual com dicas de ferramentas (Tooltip) e controle de volume em tempo real.

Customização de Áudio (Sound Test): Guia embutido na interface e suporte à pastas dedicadas (/media/music e /media/sfx) para criar a própria identidade sonora do Frontend (efeitos .wav de navegação, start, save e erro).

Apoio ao Projeto (Insert Coin): Área dedicada à filosofia do software livre com opção de doação via PIX para manter a resiliência dos servidores e o desenvolvimento do Big Blue sempre em alta velocidade.

Gestor de Netplay & Rollback (GGPO): Aba de Multiplayer online integrada diretamente na interface principal e no Big Picture, permitindo gerenciar salas (Host) ou conectar a amigos (Join) com controle total de portas de rede.

Enciclopédia de Metadados XML (DC-game.xml): Integração profunda com o banco de dados oficial de metadados do Dreamcast, exibindo avaliações estelares (★), produtoras oficiais (manufacturer), classificações indicativas e quantidade de jogadores.

Suporte Expandido a Placas Arcade (Naomi, Naomi 2 & Atomiswave): Inclusão de seletores dedicados na aba de BIOS e Emu para gerenciar, compactar e instalar as BIOS de Arcade exigidas pelo Flycast.

Temas Visuais Dinâmicos: Suporte à personalização cromática em tempo real para combinar com o seu estilo (Padrão DARK, Sonic The Hedgehog, Crazy Taxi, Shenmue e Marvel vs Capcom 2).

Hall da Fama (Top 5) & Roleta de Jogos (🎲): Exibição dos 5 jogos mais jogados no Tooltip do Dashboard baseados no Playtime Tracker e ferramenta interativa de sorteio aleatório de títulos.

A Platina da SEGA: O motor detecta o status de "Mastered" (100%) em um jogo e exibe uma recompensa visual exclusiva "🌀 PLATINA" em azul SEGA nos seus cards.

Lançador de Jogos Rápido (Frontend): Aba que exibe sua biblioteca de jogos em um elegante design de capas (cards), permitindo iniciar a emulação com apenas um duplo clique.

Galeria Visual de Save States: A janela de detalhes captura automaticamente as fotos tiradas pelo emulador e gera um mosaico dos seus saves com data, hora e peso em KB.

Diário de Bordo: Roteirize seus vídeos, anote timestamps ou salve códigos num bloco de notas interno dedicado a cada jogo, salvando nativamente tudo na sua base de dados.

Injeção de Perfis de Controle (Auto-Mapping): Configure o seu Joystick em um clique. Aba dedicada que injeta arquivos .cfg otimizados para controles do Xbox, PlayStation e 8BitDo direto no emulador.

Modo Criador de Conteúdo / Streamer (OBS Ready): Gere widgets de chroma key dinâmicos com sua arte de capa, integre textos do Now Playing direto no OBS Studio e oculte pastas sensíveis com o novo motor Anti-Leak Holográfico.

Clean Desktop (Auto-Ocultar): A interface some silenciosamente da Área de Trabalho ao carregar um jogo, retornando magicamente assim que a gameplay for encerrada.

⚠️ Avisos Importantes (Disclaimer)

Isenção de Autoria: O Flycast Updater não é de autoria dos criadores do emulador. Todos os créditos pertencem aos desenvolvedores oficiais do Flycast.

Ausência de BIOS e ROMs: Nenhum arquivo de BIOS, firmware ou ROM/ISO é fornecido ou distribuído.

Dependência Visual e Sonora: Para utilizar o Mini-Frontend com capas e rádio, são necessárias dependências como Pillow e pygame-ce embutidas no processo de build.

🚀 Como Usar

Acesse a aba Releases.

Baixe o arquivo FlycastUpdater.exe.

Execute-o e navegue pela Interface Gráfica.

⚙️ Parâmetros de Linha de Comando (CLI)

-nogui : Executa em modo texto.

-dev / -master : Força a versão de desenvolvimento ou estável.

-rollback : Restaura o último backup funcional.

-silent : Executa em segundo plano.

-backup : Executa apenas o backup na nuvem.

-reset : Refaz a configuração inicial.