"""
Flycast Auto-Updater Script - MOTOR
---------------------------
Versão: 2.0 (Versão Gold Master)
Autores: Daniel de Souza Sant'Anna, Geminix & Link-GPT
"""

import os
import sys            
import json           
import urllib.request 
from urllib.error import HTTPError, URLError
import zipfile        
import subprocess     
import shutil         
import tempfile       
import datetime       
import re
import urllib.parse
import xml.etree.ElementTree as ET

try:
    import cloud_saves
except ImportError:
    cloud_saves = None

# --- VARIÁVEIS GLOBAIS INJETADAS PELO LAUNCHER ---
SCRIPT_VERSION = "2.0"
INSTALL_DIR = os.getcwd()
SHOULD_CREATE_SHORTCUT = False 
SHOULD_CREATE_STARTUP = False
CLOUD_PROVIDER = None
CLOUD_PATH = None
VERSION_FILE = ""
LOG_FILE = ""
args_lower = []

def log_event(message):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] [v{SCRIPT_VERSION}] {message}\n")
    except Exception:
        pass

def get_dest_script_path():
    if getattr(sys, 'frozen', False):
        current_script_path = sys.executable
    else:
        current_script_path = os.path.abspath(sys.argv[0])

    dest_script_path = os.path.join(INSTALL_DIR, os.path.basename(current_script_path))

    if os.path.abspath(current_script_path) != os.path.abspath(dest_script_path):
        try:
            shutil.copy2(current_script_path, dest_script_path)
            log_event(f"Atualizador copiado para o diretório de destino: {dest_script_path}")
        except Exception as e:
            log_event(f"Aviso: Não foi possível copiar o executável: {e}")
            
    return dest_script_path

S3_BUCKETS = [
    "https://flycast-builds.s3.fr-par.scw.cloud",
    "https://flycast-builds.s3.amazonaws.com"
]

def get_user_preference():
    return 'master' 

def create_desktop_shortcut(branch_choice, dest_script_path):
    try:
        flycast_exe = os.path.join(INSTALL_DIR, "flycast.exe")
        
        if getattr(sys, 'frozen', False):
            target = dest_script_path
            args_vbs = f'"-{branch_choice} -path " & Chr(34) & "{INSTALL_DIR}" & Chr(34)'
        else:
            target = sys.executable
            args_vbs = f'Chr(34) & "{dest_script_path}" & Chr(34) & " -{branch_choice} -path " & Chr(34) & "{INSTALL_DIR}" & Chr(34)'
            
        vbs_content = f"""
Set oWS = WScript.CreateObject("WScript.Shell")
sDesktop = oWS.SpecialFolders("Desktop")
Set oLink = oWS.CreateShortcut(sDesktop & "\\Flycast ({branch_choice.capitalize()}).lnk")
oLink.TargetPath = "{target}"
oLink.Arguments = {args_vbs}
oLink.WorkingDirectory = "{INSTALL_DIR}"
oLink.IconLocation = "{flycast_exe}, 0"
oLink.Save
"""
        vbs_path = os.path.join(tempfile.gettempdir(), "create_flycast_shortcut.vbs")
        with open(vbs_path, "w", encoding="utf-8") as f:
            f.write(vbs_content)
        subprocess.run(['cscript.exe', '//Nologo', vbs_path], shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if os.path.exists(vbs_path): os.remove(vbs_path)
        print(f"\n[+] Atalho 'Flycast' apontado para a instalação com sucesso!")
    except Exception:
        pass

def create_startup_shortcut(branch_choice, dest_script_path):
    try:
        if getattr(sys, 'frozen', False):
            target = dest_script_path
            args_vbs = f'"-{branch_choice} -silent -path " & Chr(34) & "{INSTALL_DIR}" & Chr(34)'
        else:
            target = sys.executable
            args_vbs = f'Chr(34) & "{dest_script_path}" & Chr(34) & " -{branch_choice} -silent -path " & Chr(34) & "{INSTALL_DIR}" & Chr(34)'
            
        vbs_content = f"""
            Set oWS = WScript.CreateObject("WScript.Shell")
            sStartup = oWS.SpecialFolders("Startup")
            Set oLink = oWS.CreateShortcut(sStartup & "\\FlycastUpdater_Silent.lnk")
            oLink.TargetPath = "{target}"
            oLink.Arguments = {args_vbs}
            oLink.WorkingDirectory = "{INSTALL_DIR}"
            oLink.WindowStyle = 7 
            oLink.Save
        """
        vbs_path = os.path.join(tempfile.gettempdir(), "create_startup_shortcut.vbs")
        with open(vbs_path, "w", encoding="utf-8") as f:
            f.write(vbs_content)
        subprocess.run(['cscript.exe', '//Nologo', vbs_path], shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if os.path.exists(vbs_path): os.remove(vbs_path)
    except Exception:
        pass

def get_stable_release():
    msg = "Consultando a API do GitHub pela última Release Estável (Master)..."
    print(msg)
    log_event(msg)
    api_url = "https://api.github.com/repos/flyinghead/flycast/releases/latest"
    req = urllib.request.Request(api_url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req) as response:
            release = json.loads(response.read().decode('utf-8'))
    except Exception as e: 
        log_event(f"Erro ao consultar API da Master: {e}")
        return None, None
    remote_version = release.get("tag_name")
    for asset in release.get("assets", []):
        name = asset["name"].lower()
        if ("win" in name or "windows" in name) and ("debug" not in name) and name.endswith(".zip"):
            log_event(f"Pacote Master localizado: {remote_version}")
            return asset["browser_download_url"], remote_version
    return None, None

def _descobrir_buckets_oficiais():
    """Lê a página oficial flycast-builds para detectar os buckets S3/R2 ativos."""
    buckets = []
    headers = {'User-Agent': 'Mozilla/5.0'}
    base_page = "https://flyinghead.github.io/flycast-builds/"
    try:
        req = urllib.request.Request(base_page, headers=headers)
        with urllib.request.urlopen(req, timeout=8) as resp:
            html = resp.read().decode('utf-8', errors='ignore')

        textos = [html]
        scripts = re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', html, re.IGNORECASE)
        for src in scripts:
            if src.startswith(("http://", "https://")) and "flyinghead.github.io" not in src:
                continue
            js_url = urllib.parse.urljoin(base_page, src)
            try:
                req_js = urllib.request.Request(js_url, headers=headers)
                with urllib.request.urlopen(req_js, timeout=6) as resp_js:
                    textos.append(resp_js.read().decode('utf-8', errors='ignore'))
            except Exception:
                pass

        for texto in textos:
            encontrados = re.findall(
                r'https://[a-zA-Z0-9._-]*(?:flycast|s3|r2|storage|builds)[a-zA-Z0-9._-]*(?:/[a-zA-Z0-9._-]+)?',
                texto
            )
            for u in encontrados:
                u_limpa = u.rstrip('/')
                if "github.io" in u_limpa or "github.com" in u_limpa:
                    continue
                parsed = urllib.parse.urlparse(u_limpa)
                raiz = f"{parsed.scheme}://{parsed.netloc}"
                segs = [s for s in parsed.path.split('/') if s]
                if segs and "flycast" in segs[0].lower() and "." not in segs[0]:
                    candidato = f"{raiz}/{segs[0]}"
                else:
                    candidato = raiz
                if candidato not in buckets:
                    buckets.append(candidato)
    except Exception as e:
        print(f"[!] Aviso ao consultar flycast-builds: {e}")
        log_event(f"Aviso ao consultar página flycast-builds: {e}")

    for b in S3_BUCKETS:
        b_limpo = b.rstrip('/')
        if b_limpo not in buckets:
            buckets.append(b_limpo)
    return buckets


def _listar_s3(bucket, prefix="", delimiter="", max_keys=50):
    """Consulta a listagem XML padrão S3 (compatível com AWS, Scaleway e R2)."""
    params = {"list-type": "2", "max-keys": str(max_keys)}
    if prefix:
        params["prefix"] = prefix
    if delimiter:
        params["delimiter"] = delimiter
    url = f"{bucket}/?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=6) as resp:
        xml_data = resp.read()

    root = ET.fromstring(xml_data)
    keys = [el.text for el in root.iter() if el.tag.endswith('Key') and el.text]
    prefixes = []
    for cp in root.iter():
        if cp.tag.endswith('CommonPrefixes'):
            for child in cp:
                if child.tag.endswith('Prefix') and child.text:
                    prefixes.append(child.text)
    return keys, prefixes


def _escolher_zip_windows(keys):
    """Filtra a lista de arquivos S3 e retorna o melhor pacote .zip de Windows 64-bit."""
    candidatos = []
    bloqueados = (
        "debug", "pdb", "uwp", "xbox", "arm64", "arm32",
        "linux", "macos", "osx", "android", "ios", "switch",
        "flatpak", "appimage", "mingw"
    )
    for k in keys:
        kl = k.lower()
        if not kl.endswith(".zip"):
            continue
        if any(b in kl for b in bloqueados):
            continue
        if "win" in kl or kl.endswith("/flycast.zip") or kl == "flycast.zip":
            prioridade = 0
            if "dx9" in kl or "win32" in kl or ("x86" in kl and "x86_64" not in kl):
                prioridade += 10
            if "win64" in kl or "x64" in kl or "x86_64" in kl or kl.startswith("win/"):
                prioridade -= 5
            candidatos.append((prioridade, k))

    if not candidatos:
        return None
    candidatos.sort(key=lambda x: x[0])
    return candidatos[0][1]


def get_dev_release():
    msg = "Buscando histórico de código da branch 'DEV'..."
    print(msg)
    log_event(msg)

    api_url = "https://api.github.com/repos/flyinghead/flycast/commits?sha=dev&per_page=20"
    req = urllib.request.Request(api_url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            commits = json.loads(response.read().decode('utf-8'))
            commit_hashes = [commit["sha"] for commit in commits]
    except Exception as e:
        print(f"[-] Erro ao consultar API do GitHub (DEV): {e}")
        log_event(f"Erro ao consultar API da Dev: {e}")
        return None, None

    buckets = _descobrir_buckets_oficiais()
    buckets_s3_ativos = []
    buckets_fallback_head = []

    # 1. Testa cada bucket uma única vez para mapear prefixos reais e descartar URLs mortas
    for bucket in buckets:
        try:
            _, top_prefixes = _listar_s3(bucket, delimiter="/", max_keys=50)
            buckets_s3_ativos.append((bucket, top_prefixes))
        except HTTPError as e:
            log_event(f"Bucket {bucket} recusou listagem S3 (HTTP {e.code}).")
            if e.code == 403:
                buckets_fallback_head.append(bucket)
        except Exception as e:
            log_event(f"Bucket {bucket} indisponível: {e}")

    # 2. Busca via listagem S3 usando o hash curto (funciona com qualquer nome de .zip)
    for bucket, top_prefixes in buckets_s3_ativos:
        bases_busca = []
        for p in top_prefixes:
            pl = p.lower()
            if "win" in pl:
                bases_busca.append(f"{p}heads/dev-")
                bases_busca.append(f"{p}dev-")
            elif pl == "heads/":
                bases_busca.append("heads/dev-")

        for padrao in ("win/heads/dev-", "heads/dev-"):
            if padrao not in bases_busca:
                bases_busca.append(padrao)

        for commit in commit_hashes:
            short_sha = commit[:7]
            for base in bases_busca:
                try:
                    keys, _ = _listar_s3(bucket, prefix=f"{base}{short_sha}", max_keys=30)
                    melhor_key = _escolher_zip_windows(keys)
                    if melhor_key:
                        url = f"{bucket}/{urllib.parse.quote(melhor_key, safe='/')}"
                        log_event(f"Pacote Dev localizado ({melhor_key}) no commit: {commit[:10]}")
                        return url, commit
                except Exception:
                    continue

    # 3. Fallback direto por HEAD caso algum bucket tenha desativado listagem XML (403)
    for bucket in buckets_fallback_head:
        for commit in commit_hashes:
            candidatos_url = [
                f"{bucket}/win/heads/dev-{commit}/flycast.zip",
                f"{bucket}/win/heads/dev-{commit[:7]}/flycast.zip",
                f"{bucket}/heads/dev-{commit}/flycast-win64.zip",
                f"{bucket}/heads/dev-{commit[:7]}/flycast-win64.zip",
            ]
            for url in candidatos_url:
                try:
                    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}, method='HEAD')
                    urllib.request.urlopen(req, timeout=4)
                    log_event(f"Pacote Dev localizado via HEAD no commit: {commit[:10]}")
                    return url, commit
                except (HTTPError, URLError):
                    continue

    print("[-] Nenhum pacote Windows encontrado nos últimos 20 commits DEV.")
    return None, None

def launch_emulator():
    exe_path = os.path.join(INSTALL_DIR, "flycast.exe")
    if os.path.exists(exe_path):
        print("Iniciando o Flycast...")
        log_event("Execução finalizada. Inicializando emulador.")
        subprocess.Popen([exe_path], cwd=INSTALL_DIR)

def verificar_bios_local(install_dir):
    arquivos_bios = ["dc_boot.bin", "dc_flash.bin"]
    arquivos_faltantes = []
    for arquivo in arquivos_bios:
        caminho_raiz = os.path.join(install_dir, arquivo)
        caminho_data = os.path.join(install_dir, "data", arquivo)
        if not (os.path.exists(caminho_raiz) or os.path.exists(caminho_data)):
            arquivos_faltantes.append(arquivo)
    if arquivos_faltantes:
        print(f"\n[!] Aviso de BIOS: Arquivos não detectados ({', '.join(arquivos_faltantes)}).")
        log_event(f"Aviso de BIOS: Arquivos não detectados ({', '.join(arquivos_faltantes)}).")
    else:
        print(f"\n[✓] Verificação de BIOS: OK.")
        log_event("Verificação de BIOS: OK.")

def criar_backup(install_dir):
    backup_path = os.path.join(install_dir, "flycast_backup.zip")
    flycast_exe = os.path.join(install_dir, "flycast.exe")
    
    print("\n[*] Criando backup de segurança do emulador (flycast.exe)...")
    try:
        # Só cria o backup se o executável do emulador realmente existir
        if os.path.exists(flycast_exe):
            with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                # Grava APENAS o flycast.exe, com o nome limpo na raiz do ZIP
                zipf.write(flycast_exe, "flycast.exe")
            log_event("Backup do emulador (flycast.exe) criado com sucesso.")
        else:
            print("[-] flycast.exe não encontrado. Backup ignorado.")
    except Exception as e:
        print(f"[-] Erro ao criar backup: {e}")

def restaurar_backup():
    backup_path = os.path.join(INSTALL_DIR, "flycast_backup.zip")
    if not os.path.exists(backup_path):
        print(f"\n[-] Nenhum arquivo de backup encontrado.")
        return
        
    print(f"\n[*] Iniciando Rollback: Restaurando apenas o executável do emulador...")
    try:
        with zipfile.ZipFile(backup_path, 'r') as zip_ref:
            # Verifica se o flycast.exe está dentro do ZIP antes de extrair
            if "flycast.exe" in zip_ref.namelist():
                zip_ref.extract("flycast.exe", INSTALL_DIR)

                if os.path.exists(VERSION_FILE):
                    os.remove(VERSION_FILE)
                log_event("Registro de versão invalidado após rollback.")

                print("[+] Rollback concluído! Versão do emulador restaurada.")
                log_event("Rollback do flycast.exe executado com sucesso.")
            else:
                print("[-] O arquivo de backup é inválido (não contém flycast.exe).")
                log_event("Erro: Arquivo flycast.exe ausente no backup.")
    except Exception as e:
        print(f"[-] Erro crítico durante rollback: {e}")

def acionar_backup_nuvem():
    if cloud_saves and CLOUD_PROVIDER and CLOUD_PATH:
        print(f"\n[*] Verificando Saves para sincronização ({CLOUD_PROVIDER.capitalize()})...")
        log_event(f"Iniciando rotina de Sincronização em Nuvem ({CLOUD_PROVIDER.capitalize()}).")
        
        sucesso, mensagem = cloud_saves.realizar_backup(INSTALL_DIR, CLOUD_PROVIDER, CLOUD_PATH)
        
        if sucesso:
            if any(palavra in mensagem.lower() for palavra in ["nenhum", "nada", "atualizado", "não encontrados"]):
                print(f"[✓] Sincronização: {mensagem}")
                log_event(f"Cloud Save (Status): Arquivos verificados. Nada novo para enviar ({mensagem}).")
            else:
                print(f"[✓] Sincronização Concluída: {mensagem}")
                log_event(f"Cloud Save (Sucesso): Arquivos enviados/sincronizados -> {mensagem}.")
        else:
            print(f"[-] Erro de Sincronização: {mensagem}")
            log_event(f"Cloud Save (Falha/Aviso): {mensagem}")

def main():
    log_event("--- Script de Atualização Iniciado ---")
    dest_script_path = get_dest_script_path()
    
    if '-rollback' in args_lower:
        restaurar_backup()
        return

    if '-backup' in args_lower:
        if cloud_saves and CLOUD_PROVIDER:
            acionar_backup_nuvem()
        else:
            print("[-] Nenhuma nuvem configurada para backup.")
            log_event("Backup abortado: Nenhuma nuvem configurada.")
        return

    branch_choice = get_user_preference()
    log_event(f"Iniciando rotina de verificação para a branch: {branch_choice.upper()}")
    download_url, remote_version = get_stable_release() if branch_choice == 'master' else get_dev_release()
        
    if not download_url:
        print(f"Erro: Não foi possível localizar os arquivos para {branch_choice.upper()}.")
        log_event(f"Erro Crítico: Download URL não localizada para {branch_choice.upper()}.")
        return False

    print(f"Pacote localizado! (Commit: {remote_version[:10]})")
    local_version = ""
    if os.path.exists(VERSION_FILE):
        with open(VERSION_FILE, "r") as f:
            local_version = f.read().strip()

    if (
        local_version == remote_version
        and os.path.isfile(os.path.join(INSTALL_DIR, "flycast.exe"))
    ):
        print(f"O Flycast ({branch_choice.upper()}) já está atualizado!")
        log_event(f"Validação: A versão instalada ({local_version[:10]}) já é a mais recente.")
        if SHOULD_CREATE_SHORTCUT: create_desktop_shortcut(branch_choice, dest_script_path)
        if SHOULD_CREATE_STARTUP: create_startup_shortcut(branch_choice, dest_script_path)
        acionar_backup_nuvem() 
        launch_emulator()
        return

    print(f"Nova versão detectada. Iniciando download...")
    log_event(f"Nova versão detectada ({remote_version[:10]}). Iniciando o download do arquivo ZIP...")
    download_path = os.path.join(INSTALL_DIR, "flycast_update.zip")
    
    try:
        req = urllib.request.Request(download_url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req) as response, open(download_path, 'wb') as out_file:
            tamanho_total = response.getheader('Content-Length')
            if tamanho_total is None:
                out_file.write(response.read())
            else:
                tamanho_total = int(tamanho_total)
                tamanho_baixado = 0
                print("") 
                while True:
                    bloco = response.read(8192)
                    if not bloco: break
                    tamanho_baixado += len(bloco)
                    out_file.write(bloco)
                    
                    porcentagem = int(tamanho_baixado * 100 / tamanho_total)
                    tamanho_barra = 40
                    preenchido = int(tamanho_barra * tamanho_baixado // tamanho_total)
                    
                    if preenchido == tamanho_barra:
                        barra = '█' * tamanho_barra
                    else:
                        barra = '█' * preenchido + '🦔' + '-' * (tamanho_barra - preenchido - 1)
                    
                    mb_baixado = tamanho_baixado / (1024 * 1024)
                    mb_total = tamanho_total / (1024 * 1024)
                    
                    sys.stdout.write(f'\r[*] Progresso: |{barra}| {porcentagem}% ({mb_baixado:.1f}MB / {mb_total:.1f}MB)')
                    sys.stdout.flush()
                print("\n")
        log_event("Download do pacote de atualização concluído com sucesso.")
    except Exception as e:
        print(f"\nErro no download: {e}")
        log_event(f"Erro Crítico durante o download: {e}")
        return False

    print("Extraindo arquivos e substituindo a versão antiga...")
    log_event("Iniciando rotina de extração de arquivos...")
    criar_backup(INSTALL_DIR)
    try:
        with zipfile.ZipFile(download_path, 'r') as zip_ref:
            zip_ref.extractall(INSTALL_DIR)
        log_event("Extração concluída e arquivos substituídos.")
    except Exception as e:
        print(f"Erro na extração: {e}")
        log_event(f"Erro Crítico durante a extração: {e}")
        return False
    finally:
        try:
            if os.path.exists(download_path):
                os.remove(download_path)
        except OSError as e:
            log_event(f"Aviso: Não foi possível remover o pacote temporário: {e}")

    with open(VERSION_FILE, "w") as f: f.write(remote_version)
    log_event("Arquivo version.txt atualizado.")
    
    verificar_bios_local(INSTALL_DIR)

    print(f"Sucesso! Flycast atualizado.")
    log_event(f"Ciclo de Atualização concluído com sucesso. Emulador pronto.")
    
    if SHOULD_CREATE_SHORTCUT: create_desktop_shortcut(branch_choice, dest_script_path)
    if SHOULD_CREATE_STARTUP: create_startup_shortcut(branch_choice, dest_script_path)
    
    acionar_backup_nuvem()
    launch_emulator()

if __name__ == "__main__":
    main()