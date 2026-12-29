import os
import sys
import json
import xml.etree.ElementTree as ET
import re
import urllib.request
import urllib.parse
from functools import lru_cache
from data_cache import json_files


@lru_cache(maxsize=4)
def _carregar_xml_cache(caminho, modificacao_ns, tamanho):
    root = ET.parse(caminho).getroot()
    indice = {}
    nomes = []
    for posicao, game in enumerate(root.findall('game')):
        nome = simplificar(game.get('name', ''))
        indice.setdefault(nome, (posicao, game))
        nomes.append((nome, game))
    return root, indice, tuple(nomes)


def _dados_xml(caminho):
    caminho = os.path.normcase(os.path.realpath(caminho))
    info = os.stat(caminho)

    return _carregar_xml_cache(
        caminho,
        info.st_mtime_ns,
        info.st_size,
    )


def carregar_xml(caminho):
    return _dados_xml(caminho)[0]


def localizar_jogo_xml(caminho, nome_jogo, nome_rom):
    _, indice, nomes = _dados_xml(caminho)
    candidatos = []
    if nome_jogo in indice:
        candidatos.append(indice[nome_jogo])
    if nome_rom and nome_rom in indice:
        candidatos.append(indice[nome_rom])
    if candidatos:
        # A consulta anterior escolhia o primeiro jogo na ordem do XML.
        return min(candidatos, key=lambda item: item[0])[1]

    for nome, game in nomes:
        if (len(nome_jogo) > 3 and (nome_jogo in nome or nome in nome_jogo)) or \
           (nome_rom and len(nome_rom) > 3 and (nome_rom in nome or nome in nome_rom)):
            return game
    return None

def traduzir_texto(texto, idioma_destino="pt", cancelar=None):
    if not texto or len(texto) < 5: return texto
    
    # Extrai só a raiz do idioma (ex: 'pt-br' vira 'pt') para não dar erro na API
    idioma_alvo = idioma_destino[:2] if idioma_destino else "pt"
    if idioma_alvo == "en": return texto
    
    try:
        import urllib.request, urllib.parse, json
        
        # 👇 MODO ESCOPETA: Fatiando o texto em blocos para burlar o bloqueio do Google 👇
        frases = texto.split('. ')
        pedacos = []
        bloco = ""
        for frase in frases:
            # Mantém os blocos curtos e seguros (abaixo de 800 caracteres)
            if len(bloco) + len(frase) < 800:
                bloco += frase + ". "
            else:
                pedacos.append(bloco)
                bloco = frase + ". "
        if bloco: pedacos.append(bloco)
        
        texto_traduzido = ""
        
        # Dispara cada bloco silenciosamente e junta a tradução
        for pedaco in pedacos:
            if cancelar is not None and cancelar.is_set():
                return texto
            if not pedaco.strip(): continue
            url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl={idioma_alvo}&dt=t&q={urllib.parse.quote(pedaco.strip())}"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=5) as response:
                resultado = json.loads(response.read().decode('utf-8'))
                texto_traduzido += "".join([frase[0] for frase in resultado[0] if frase[0]]) + " "
                
        return texto_traduzido.strip()
        
    except Exception as e:
        # Deixa o rastro do sangue no console para sabermos quem atirou
        #print(f"⚠️ Radar de Tradução falhou: {e}") 
        return texto

def simplificar(texto):
    return re.sub(r'[^a-z0-9]', '', str(texto).lower())

def gerar_estrelas(nota_str):
    try:
        nota = float(nota_str)
        cheias = int(round(nota))
        if cheias > 5: cheias = 5
        if cheias < 0: cheias = 0
        vazias = 5 - cheias
        return f"{'★' * cheias}{'☆' * vazias} ({nota_str}/5.0)"
    except:
        return ""

def buscar_metadados(
    nome_jogo,
    rom_path,
    install_path,
    idioma_app="pt",
    incluir_sinopse=True,
    traduzir_sinopse=True,
):
    dados = {
        "score": "", "manufacturer": "", "dev": "", "rating": "", "player": "", "story": ""
    }
    
    try: base_embutida = sys._MEIPASS
    except Exception: base_embutida = os.path.dirname(os.path.abspath(__file__))
    
    s_jogo = simplificar(nome_jogo)
    rom_basename = os.path.splitext(os.path.basename(rom_path))[0] if rom_path else ""
    s_rom = simplificar(rom_basename) if rom_basename else ""
    
    nomes_xml = ["DC-game.xml", "DC-gamedb.xml"]
    xml_encontrado = None
    
    for nome_arquivo in nomes_xml:
        xml_paths = [
            os.path.join(install_path, nome_arquivo), 
            os.path.join(base_embutida, nome_arquivo), 
            os.path.join(os.getcwd(), nome_arquivo), 
            os.path.join(os.getcwd(), "..", nome_arquivo) 
        ]
        for xp in xml_paths:
            if os.path.exists(xp):
                xml_encontrado = xp
                break
        if xml_encontrado: break
            
    if xml_encontrado:
        try:
            match_node = localizar_jogo_xml(xml_encontrado, s_jogo, s_rom)
                        
            if match_node is not None:
                n_score = match_node.find('score')
                if n_score is not None and n_score.text: dados["score"] = n_score.text
                
                n_manuf = match_node.find('manufacturer')
                if n_manuf is not None and n_manuf.text: dados["manufacturer"] = n_manuf.text

                n_dev = match_node.find('dev')
                if n_dev is not None and n_dev.text: dados["dev"] = n_dev.text
                
                n_rating = match_node.find('rating')
                if n_rating is not None and n_rating.text: dados["rating"] = n_rating.text
                
                n_player = match_node.find('player')
                if n_player is not None and n_player.text: dados["player"] = n_player.text
                
                n_story = match_node.find('story')
                if n_story is not None and n_story.text: dados["story"] = n_story.text
        except: pass

    if not incluir_sinopse:
        return dados

    if not dados["story"]:
        db_paths = [
            os.path.join(install_path, "data", "flycast-gamedb.json"),
            os.path.join(install_path, "data", "boxart", "flycast-gamedb.json"),
            os.path.join(install_path, "flycast-gamedb.json")
        ]
        sinopse_parcial = None
        for db_path in db_paths:
            if os.path.exists(db_path):
                try:
                    db_data = json_files.load(db_path, {})
                    lista_db = db_data if isinstance(db_data, list) else db_data.values()
                    for info in lista_db:
                        if isinstance(info, dict):
                            db_name = simplificar(info.get("name", info.get("title", "")))
                            db_file = simplificar(info.get("file_name", info.get("fileName", "")))
                            
                            if s_jogo == db_name or (s_rom and s_rom == db_file):
                                overview = info.get("overview", "")
                                if overview:
                                    dados["story"] = overview
                                    break
                            if not sinopse_parcial:
                                if (len(s_jogo) > 3 and (s_jogo in db_name or s_jogo in db_file)) or \
                                   (len(db_name) > 3 and db_name in s_jogo) or \
                                   (s_rom and len(s_rom) > 3 and s_rom in db_file):
                                    overview = info.get("overview", "")
                                    if overview: sinopse_parcial = overview
                except: pass
            if dados["story"]: break
            
        if not dados["story"] and sinopse_parcial:
            dados["story"] = sinopse_parcial
            
    if not dados["story"]:
        dados["story"] = "Nenhuma sinopse oficial encontrada no banco de dados."
    else:
        # --- MÁGICA FINAL: TRADUZ PARA O IDIOMA ATUAL DA INTERFACE ---
        # Se a interface não estiver em inglês, ele aciona o tradutor mágico.
        if traduzir_sinopse and idioma_app != "en":
            dados["story"] = traduzir_texto(dados["story"], idioma_app)
            
    return dados