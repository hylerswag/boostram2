# -*- coding: utf-8 -*-
"""
BoostRAM Pro 3.0 - Ultimate Gaming Suite (Windows 10/11)
Instalar:  pip install psutil pystray pillow     (pystray/pillow = icone na bandeja, opcional)
Rodar:     python boostram_pro.py               (--bandeja inicia escondido)
"""
import os, sys, re, csv, json, time, math, random, queue, ctypes, tempfile, platform, threading, subprocess, traceback, shutil, winreg, socket, statistics, urllib.request, urllib.error, hashlib
from datetime import date
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

if os.name != "nt":
    print("Este app e para Windows."); sys.exit()
try:
    import psutil
except ImportError:
    ctypes.windll.user32.MessageBoxW(0, "Rode no CMD: pip install psutil", "BoostRAM Pro", 0); sys.exit()
try:
    import pystray
    from PIL import Image, ImageDraw
except Exception:
    pystray = None

# ---------- admin (necessario para otimizar processos de outros usuarios/servicos) ----------
def eh_admin():
    try: return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception: return False
if not eh_admin() and "--semadmin" not in sys.argv:
    _sc = os.path.abspath(sys.argv[0])
    _args = " ".join([f'"{_sc}"'] + [f'"{a}"' for a in sys.argv[1:]])
    if ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, _args, os.path.dirname(_sc), 1) > 32:
        sys.exit()          # abriu a versao com admin; se voce cancelar o UAC, segue sem admin

APP_VERSION = "3.0.1"
GITHUB_OWNER = "hylerswag"
GITHUB_REPO = "boostram2"
GITHUB_RELEASE_API = f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/releases/latest"
APP = Path(os.getenv("APPDATA", Path.home())) / "BoostRAM"; APP.mkdir(exist_ok=True)
CFG, SESS = APP / "config_pro.json", APP / "sessoes_pro.csv"
TEMAS = {True: dict(BG="#080b16", PN="#111827", NEON="#a78bfa", TXT="#f4f2ff", RED="#fb7185", GRN="#5eead4", YEL="#fbbf24", SEL="#3b2d63", TABFG="#ffffff"),
         False: dict(BG="#070b14", PN="#101b2b", NEON="#22d3ee", TXT="#e6faff", RED="#ff4d6d", GRN="#2dff9a", YEL="#ffd84d", SEL="#12507a", TABFG="#070b1a")}
BG, PN, NEON, TXT, RED, GRN, YEL, SEL, TABFG = (TEMAS[True][k] for k in ("BG", "PN", "NEON", "TXT", "RED", "GRN", "YEL", "SEL", "TABFG"))
LUZ = ["#ff4d5e", "#ffd166", "#5cc8ff", "#ffffff"]
EMO = {"Painel": "🎄", "Perfis": "🎁", "Jogo e FPS": "🎮", "Diagnostico": "🩺", "Disco": "💾", "Sessoes": "📜", "Vigia": "👁", "Red Dead": "🤠"}

DEF = {"limite_ram": 80, "intervalo": 15, "vigia": True, "modo_jogo": True, "temp_jogo": True, "natal": False, "extra_total": 7,
       "trim_perfis": True, "trim_total": True, "prio_jogo": True, "prio_bg": True, "plano": True, "jogos_extra": {}, "rdr_testes": [],
       "calib": {}, "gpu_tier": None, "cpu_tier": None, "autostart": False,
       "apps": {"opera.exe": True, "discord.exe": True, "spotify.exe": True, "steamwebhelper.exe": True,
                "steam.exe": True, "steamservice.exe": True, "msedgewebview2.exe": True,
                "onedrive.exe": True, "chrome.exe": False}}
def carregar():
    c = json.loads(json.dumps(DEF))
    try:
        for k, v in json.loads(CFG.read_text(encoding="utf-8")).items():
            if k not in DEF: continue
            if k == "apps" and isinstance(v, dict): c[k] = {a: bool(b) for a, b in v.items() if isinstance(a, str) and isinstance(b, bool)} or c[k]
            elif DEF[k] is None and (v is None or isinstance(v, int)): c[k] = v
            elif DEF[k] is not None and k != "apps" and isinstance(v, type(DEF[k])): c[k] = v
    except Exception: pass
    return c
def salvar(c):
    try: CFG.write_text(json.dumps(c, indent=1), encoding="utf-8")
    except Exception: pass

PROTEG = {"system", "registry", "smss.exe", "csrss.exe", "wininit.exe", "services.exe", "lsass.exe", "winlogon.exe",
          "dwm.exe", "explorer.exe", "svchost.exe", "memory compression", "fontdrvhost.exe", "audiodg.exe",
          "python.exe", "pythonw.exe", "searchhost.exe", "msmpeng.exe", "vgc.exe", "vgtray.exe",
          "easyanticheat.exe", "beservice.exe", "startmenuexperiencehost.exe", "shellexperiencehost.exe"}
IGN = PROTEG | {"chrome.exe", "opera.exe", "msedge.exe", "firefox.exe", "discord.exe", "spotify.exe", "code.exe",
                "steam.exe", "steamwebhelper.exe", "taskmgr.exe", "cmd.exe", "powershell.exe", "slack.exe",
                "windowsterminal.exe", "applicationframehost.exe", "onedrive.exe", "whatsapp.exe", "telegram.exe"}
DESNEC = ["widgets.exe", "phoneexperiencehost.exe", "yourphone.exe", "gamebar.exe", "teams.exe", "onedrive.exe"]

# ---------- banco de jogos: ref = FPS com GPU nivel 5, 1080p, preset Medio; cpu = teto de FPS da CPU nivel 5 ----------
GAMES = {
 "valorant": dict(nome="Valorant", exe=["valorant-win64-shipping.exe"], ref=180, cpu=260, ram=4, cap=600,
   dica="Material/Detalhe/Texturas: Baixo | Sombras: Desligado | Anti-aliasing: MSAA 1x ou Desligado | Vsync: Desligado | Limitar FPS: 1.5x o refresh do monitor."),
 "rdr2": dict(nome="Red Dead Redemption 2", exe=["rdr2.exe"], ref=48, cpu=75, ram=8, cap=200,
   dica="Use Vulkan se crashar no DX12 (ou o contrario) | Qualidade de textura: Media | Sombras/Volumetricos/Reflexos: Baixo | TAA: Medio | Desligue Vsync | Mantenha o arquivo de paginacao no SSD."),
 "cs2": dict(nome="Counter-Strike 2", exe=["cs2.exe"], ref=110, cpu=150, ram=8, cap=500,
   dica="Sombras: Medio/Baixo | Modelo/Textura: Medio | Boost de contraste ligado | Anti-aliasing: CMAA2 | Fechar o Opera GX antes de jogar."),
 "fortnite": dict(nome="Fortnite", exe=["fortniteclient-win64-shipping.exe"], ref=85, cpu=130, ram=8, cap=300,
   dica="Modo Desempenho (DX11) em PCs fracos | Distancia de visao: Media | Sombras/Efeitos/Pos-processamento: Baixo | Resolucao 3D: 75-100%."),
 "gta5": dict(nome="GTA V", exe=["gta5.exe", "gta5_enhanced.exe"], ref=105, cpu=140, ram=6, cap=250,
   dica="Densidade populacional: 50-70% | Sombras: Normal | MSAA: Desligado | Grama: Normal | Desligue Vsync."),
 "minecraft": dict(nome="Minecraft Java", exe=["javaw.exe"], ref=200, cpu=220, ram=4, cap=400,
   dica="Instale Sodium/Lithium | Distancia de renderizacao: 8-12 | Aloque 3-4 GB de RAM no launcher (nao mais) | Particulas: Minimas."),
 "lol": dict(nome="League of Legends", exe=["league of legends.exe"], ref=200, cpu=300, ram=4, cap=300,
   dica="Qualidade de personagens/ambiente: Media | Sombras: Desligado | Limite FPS: 144 ou 60 | Modo janela sem borda."),
 "apex": dict(nome="Apex Legends", exe=["r5apex.exe", "r5apex_dx12.exe"], ref=85, cpu=120, ram=8, cap=300,
   dica="Textura: 2-3 GB | Sombras e Efeitos: Baixo | Oclusao ambiental: Desligado | Limite FPS: 72 ou 144."),
 "cyberpunk": dict(nome="Cyberpunk 2077", exe=["cyberpunk2077.exe"], ref=40, cpu=65, ram=12, cap=200,
   dica="Preset Baixo + FSR/DLSS em Desempenho | Ray tracing Desligado | Densidade de multidao: Media/Baixa."),
 "roblox": dict(nome="Roblox", exe=["robloxplayerbeta.exe"], ref=120, cpu=180, ram=4, cap=240,
   dica="Qualidade grafica: 5-7 manual | Desative sombras no Studio/jogo quando possivel."),
 "emulador": dict(nome="Jogo no BlueStacks", exe=["hd-player.exe"], ref=60, cpu=70, ram=4, cap=120,
   dica="Motor grafico: DirectX (ou OpenGL se der erro) | 2-3 nucleos e 2 GB de RAM no emulador | Ative Virtualizacao (VT-x) na BIOS."),
 "generico": dict(nome="Jogo (nao reconhecido)", exe=[], ref=60, cpu=90, ram=6, cap=240,
   dica="Resolucao nativa com preset Medio; se travar, baixe Sombras, Anti-aliasing e Efeitos primeiro (maior ganho, menor perda visual)."),
}
EXE = {e: k for k, g in GAMES.items() for e in g["exe"]}
NOME2KEY = {g["nome"]: k for k, g in GAMES.items() if k != "generico"}
PRE = {"Baixo": 1.45, "Medio": 1.0, "Alto": 0.72, "Ultra": 0.5}
RES = {"720p": 1.7, "900p": 1.3, "1080p": 1.0, "1440p": 0.62, "4K": 0.3}

GPU_T = [(r"rtx (40[89]0|50[6-9]0)|rx 7900|rx 7800", 10), (r"rtx (4070|3080|3090)|rx (6800|6900|7700)", 9),
         (r"rtx (4060|3070|2080)|rx (6700|6750)|gtx 1080 ti", 8), (r"rtx (3060|2070)|rx (6600|6650|5700)|gtx 1080", 7),
         (r"rtx 2060|gtx 1660|gtx 1070|rx (5600|5500|6500|590)", 6), (r"gtx 1650|gtx 1060|gtx 980|rx (580|570|480)", 5),
         (r"gtx 1050|gtx 960|gtx 970|gtx 950|rx 560|gtx 750", 4), (r"gt 1030|rx 550|rx 460|iris xe|vega|radeon graphics|780m|680m", 3),
         (r"uhd|hd graphics|intel.*graphics", 2)]
CPU_T = [(r"i9|ryzen 9|i7-1[2-4]|ryzen 7 [57]", 9), (r"i7-(8|9|10|11)|ryzen 7|i5-1[2-4]|ryzen 5 [5-9]", 7),
         (r"i5-(8|9|10|11)|ryzen 5|i7-[4-7]", 6), (r"i5-[4-7]|ryzen 3|i3-(8|9|1)|fx-8", 5),
         (r"i3|fx|athlon|pentium|celeron|a[4-9]-|core 2", 3)]
def tier(txt, tabela, padrao):
    t = txt.lower(); m = [v for p, v in tabela if re.search(p, t)]
    return (max(m) if tabela is GPU_T else m[0]) if m else padrao

# ---------- utilitarios de sistema ----------
k32, psapi = ctypes.windll.kernel32, ctypes.windll.psapi
def sh(cmd, t=30):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=t, creationflags=0x08000000,
                              shell=isinstance(cmd, str), encoding="utf-8", errors="ignore").stdout.strip()
    except Exception: return ""
def ps(c): return sh(["powershell", "-NoProfile", "-Command", c], 45)
def trim(pid):
    h = k32.OpenProcess(0x0100 | 0x0400, False, pid)   # SET_QUOTA | QUERY_INFORMATION
    if not h: return False
    try: return bool(psapi.EmptyWorkingSet(h))
    finally: k32.CloseHandle(h)
def fg_proc():
    try:
        u = ctypes.windll.user32; pid = ctypes.c_ulong()
        u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(pid)); return psutil.Process(pid.value)
    except Exception: return None
HP = "8c5e7fda-e8bf-4a96-9a85-a6e9c35f9a4a"
def plano_atual():
    m = re.search(r"([0-9a-fA-F-]{36})", sh("powercfg /getactivescheme")); return m.group(1) if m else None
def set_plano(g): sh(f"powercfg /setactive {g}")
def limpar_temp():
    t = 0
    for d in {tempfile.gettempdir(), r"C:\Windows\Temp"}:
        for r, ds, fs in os.walk(d, topdown=False):
            for f in fs:
                p = os.path.join(r, f)
                try: s = os.path.getsize(p); os.remove(p); t += s
                except Exception: pass
            for x in ds:
                try: os.rmdir(os.path.join(r, x))
                except Exception: pass
    return t / 2**20
def pasta_tam(path, limite=20):
    t, fim = 0, time.time() + limite
    for r, _, fs in os.walk(path):
        for f in fs:
            try: t += os.path.getsize(os.path.join(r, f))
            except Exception: pass
        if time.time() > fim: break
    return t
def achar_jogo():
    for p in psutil.process_iter(["name"]):
        n = (p.info["name"] or "").lower()
        if n in EXE: return EXE[n], p
    f = fg_proc()
    try:
        if f and f.name().lower() not in IGN and f.memory_info().rss > 1.5 * 2**30: return "generico", f
    except Exception: pass
    return None, None

# ---------- IA local de FPS (modelo de gargalo + calibracao que aprende com o FPS real que voce informa) ----------
def prever_raw(key, gt, ct, res, pre, ram_gb):
    g = GAMES[key]; f = lambda t: 1.35 ** (t - 5)
    gpu = g["ref"] * f(gt) * PRE[pre] * RES[res]; cpu = g["cpu"] * f(ct)
    fps = (gpu ** -3 + cpu ** -3) ** (-1 / 3)                 # gargalo suave entre GPU e CPU
    fps *= 0.7 if ram_gb < g["ram"] else (0.9 if ram_gb < g["ram"] * 1.5 else 1.0)
    return min(fps, g["cap"])

# ---------- Red Dead: API grafica e deteccao de travamentos ----------
_RX = []
def rdr_xml():
    if not _RX:
        d = ps("[Environment]::GetFolderPath('MyDocuments')") or str(Path.home() / "Documents")
        _RX.append(Path(d) / "Rockstar Games" / "Red Dead Redemption 2" / "Settings" / "system.xml")
    return _RX[0]
def rdr_api():
    try:
        m = re.search(r"<API>\s*kSettingAPI_(\w+)\s*</API>", rdr_xml().read_bytes().decode("utf-8", "ignore")); return m.group(1) if m else None
    except Exception: return None
def rdr_crash_desde(t0):
    d = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0))
    o = ps("(Get-WinEvent -FilterHashtable @{LogName='Application';Id=1000,1001;StartTime=[datetime]'" + d + "'} -ErrorAction SilentlyContinue | ? { $_.Message -match 'RDR2' } | Measure-Object).Count")
    return o.strip().isdigit() and int(o) > 0

# ---------- diagnostico ----------
def diagnostico():
    r, vm = [], psutil.virtual_memory()
    if vm.percent > 85: r.append(("ALTO", f"RAM em {vm.percent:.0f}% de uso", "Otimizar a RAM e fechar apps desnecessarios", "otimizar"))
    sw = psutil.swap_memory().total / 2**30
    if sw < 8: r.append(("MEDIO", f"Arquivo de paginacao pequeno ({sw:.1f} GB)", "Aumente para 16384-32768 MB no SSD (evita crash de jogo)", None))
    try:
        du = psutil.disk_usage("C:\\")
        if du.percent > 85: r.append(("ALTO", f"SSD C: {du.percent:.0f}% cheio", "Limpar temporarios e mover jogos para o HD", "temp"))
    except Exception: pass
    tmp = sum(pasta_tam(d, 8) for d in {tempfile.gettempdir()}) / 2**30
    if tmp > 1: r.append(("MEDIO", f"{tmp:.1f} GB de arquivos temporarios", "Limpar temporarios", "temp"))
    if plano_atual() and plano_atual().lower() != HP: r.append(("MEDIO", "Plano de energia nao esta em Alto desempenho", "Ativar Alto desempenho", "plano"))
    gm = sh(r'reg query "HKCU\Software\Microsoft\GameBar" /v AutoGameModeEnabled')
    if "0x0" in gm: r.append(("MEDIO", "Modo Jogo do Windows desligado", "Ativar Modo Jogo", "gamemode"))
    st = ps("(Get-CimInstance Win32_StartupCommand | Measure-Object).Count")
    if st.isdigit() and int(st) > 10: r.append(("MEDIO", f"{st} programas iniciam com o Windows", "Desativar os que nao usa", "startup"))
    for l in ps("Get-PhysicalDisk | % { $_.FriendlyName+' | '+$_.MediaType+' | '+$_.HealthStatus }").splitlines():
        if l and "Healthy" not in l: r.append(("ALTO", f"Disco com alerta: {l}", "Faca backup e verifique o disco (chkdsk / CrystalDiskInfo)", None))
    ev = ps("Get-WinEvent -FilterHashtable @{LogName='System';Id=41,1001,6008;StartTime=(Get-Date).AddDays(-14)} -MaxEvents 8 -ErrorAction SilentlyContinue | % { $_.TimeCreated.ToString('dd/MM HH:mm')+' (ID '+$_.Id+')' }")
    if ev:
        r.append(("ALTO", "Reinicios/desligamentos inesperados nos ultimos 14 dias: " + "; ".join(ev.splitlines()[:4]),
                  "Causas comuns: fonte/energia, superaquecimento, driver de video, RAM defeituosa. Teste a RAM e limpe o PC", "mdsched"))
    top = sorted(psutil.process_iter(["name", "memory_info"]), key=lambda p: -(p.info["memory_info"].rss if p.info["memory_info"] else 0))[:5]
    r.append(("INFO", "Top RAM: " + ", ".join(f"{p.info['name']} {p.info['memory_info'].rss/2**20:.0f}MB" for p in top), "Coloque os maiores nos Perfis", None))
    if not r[:-1]: r.insert(0, ("OK", "Nenhum problema grave encontrado", "-", None))
    return r

def hardware():
    return {"cpu": ps("(Get-CimInstance Win32_Processor).Name") or platform.processor(),
            "gpu": ps("(Get-CimInstance Win32_VideoController | Select -Expand Name) -join ' | '"),
            "ram": ps("Get-CimInstance Win32_PhysicalMemory | % { '{0}GB {1} {2}MHz {3}' -f ($_.Capacity/1GB),$_.Manufacturer,$_.Speed,$_.PartNumber }"),
            "placa": ps("(Get-CimInstance Win32_BaseBoard | % { $_.Manufacturer + ' ' + $_.Product })"),
            "nuc": f"{psutil.cpu_count(False)} nucleos / {psutil.cpu_count()} threads"}

# ---------- vigia ----------
class Vigia(threading.Thread):
    def __init__(s, app): super().__init__(daemon=True); s.a = app; s.jogo = None; s.ult = 0; s.am = []; s.plano = None; s.mb = 0
    def run(s):
        while True:
            try: s.tick()
            except Exception as e: s.a.log(f"[vigia] erro: {e}")
            time.sleep(3)
    def tick(s):
        a, c = s.a, s.a.cfg
        if not c["vigia"]: return
        k, p = achar_jogo()
        if k and s.jogo is None: s.entrar(k, p)
        elif not k and s.jogo is not None: s.sair()
        if s.jogo: s.am.append((psutil.virtual_memory().percent, psutil.cpu_percent(None)))
        if psutil.virtual_memory().percent >= c["limite_ram"] and time.time() - s.ult > max(5, c["intervalo"]) and (c["trim_perfis"] or c["trim_total"]):
            s.ult = time.time(); skip = {p.pid} if p else set(); mb = 0
            if c["trim_perfis"]: mb += a.otimizar(False, skip)
            if c["trim_total"] and psutil.virtual_memory().percent >= c["limite_ram"] + c["extra_total"]: mb += a.otimizar(True, skip)
            s.mb += mb
            a.log(f"[vigia] RAM acima de {c['limite_ram']}% -> liberou {mb:.0f} MB")
    def entrar(s, k, p):
        a = s.a; s.jogo, s.t0, s.am, s.mb = k, time.time(), [], 0; a.jogo = k; s.plano = None; s.api0 = rdr_api() if k == "rdr2" else None
        a.log(f"[vigia] Jogo detectado: {GAMES[k]['nome']} ({p.name()})")
        if a.cfg["modo_jogo"]:
            if a.cfg["prio_jogo"]:
                try: p.nice(psutil.HIGH_PRIORITY_CLASS)
                except Exception: pass
            if a.cfg["plano"]: s.plano = plano_atual(); set_plano(HP)
            if a.cfg["prio_bg"]: a.prioridade(psutil.BELOW_NORMAL_PRIORITY_CLASS)
            if a.cfg["temp_jogo"]: a.log(f"[vigia] Temporarios limpos: {limpar_temp():.0f} MB")
            mb = a.otimizar(False, {p.pid}) if a.cfg["trim_perfis"] else 0; s.mb += mb; a.log(f"[vigia] Modo jogo ativo, liberou {mb:.0f} MB")
        a.ui(a.sugerir_auto)
    def sair(s):
        a = s.a; mins = (time.time() - s.t0) / 60; am = s.am or [(0, 0)]
        a.prioridade(psutil.NORMAL_PRIORITY_CLASS)
        if s.plano: set_plano(s.plano)
        lin = [time.strftime("%d/%m/%Y %H:%M"), GAMES[s.jogo]["nome"], f"{mins:.0f}", f"{sum(x[0] for x in am)/len(am):.0f}",
               f"{max(x[0] for x in am):.0f}", f"{sum(x[1] for x in am)/len(am):.0f}", f"{s.mb:.0f}"]
        try:
            novo = not SESS.exists()
            with open(SESS, "a", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                if novo: w.writerow(["data", "jogo", "min", "ram_media%", "ram_pico%", "cpu_media%", "mb_liberados"])
                w.writerow(lin)
        except Exception: pass
        a.log(f"[vigia] Sessao encerrada: {lin[1]} {lin[2]} min | RAM pico {lin[4]}%"); s.jogo = None; a.jogo = None
        if lin[1] == GAMES["rdr2"]["nome"]:
            time.sleep(4); cr = rdr_crash_desde(s.t0); a.rdr_registrar(s.api0, cr, mins)
            a.log("[vigia] Red Dead: " + ("travamento detectado" if cr else "sem travamentos registrados")); a.ui(a.rdr_refresh)
        a.ui(a.ler_sessoes)

# ---------- interface ----------
class App:
    def __init__(s):
        s.cfg, s.q, s.hr, s.hc, s.jogo, s.ultimo, s.icon, s.hw = carregar(), queue.Queue(), [], [], None, None, None, {}
        s.net_last = psutil.net_io_counters()
        s.net_last_time = time.monotonic()
        s.tema = TEMAS[bool(s.cfg["natal"])]; globals().update(s.tema)
        EXE.update({e: k for e, k in s.cfg["jogos_extra"].items() if k in GAMES})
        s.root = tk.Tk(); s.root.title("BoostRAM Pro 3.0.1 | Ultimate Gaming Suite"); s.root.geometry("1440x920"); s.root.minsize(1120, 760); s.root.configure(bg=BG)
        s.root.report_callback_exception = s.erro_cb
        try:
            if getattr(sys, "frozen", False):
                s.root.iconbitmap(default=os.path.join(sys._MEIPASS, "BoostRAM_Pro_Icon.ico"))
            else:
                s.root.iconbitmap(default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "BoostRAM_Pro_Icon.ico"))
        except Exception: pass
        s.estilo(); s.build()
        s.log("BoostRAM Pro 3.0.1 iniciado. Ultimate Gaming Suite carregada.")
        threading.Thread(target=s.ler_hw, daemon=True).start()
        s.vigia = Vigia(s); s.vigia.start()
        s.root.after(200, s.poll); s.root.after(1000, s.tick)
        s.root.after(8000, s.check_updates)  # verificacao automatica, sem bloquear a inicializacao
        s.root.protocol("WM_DELETE_WINDOW", s.tray if pystray else s.sair)
        if "--bandeja" in sys.argv: s.root.after(600, s.tray)
    def ui(s, fn): s.q.put(fn)
    def poll(s):
        while not s.q.empty():
            try: s.q.get()()
            except Exception: pass
        s.root.after(200, s.poll)
    def log(s, m):
        def f(): s.txt.insert("end", time.strftime("%H:%M:%S ") + m + "\n"); s.txt.see("end")
        if m.startswith("[vigia]"): s.ult_vigia = m[8:]
        s.ui(f)
    def estilo(s):
        st = ttk.Style(); st.theme_use("clam")
        st.configure("TFrame", background=BG)
        st.configure("Treeview", background=PN, fieldbackground=PN, foreground=TXT, rowheight=32,
                     borderwidth=0, font=("Segoe UI", 9))
        st.configure("Treeview.Heading", background="#17243a", foreground=NEON,
                     font=("Segoe UI", 9, "bold"), relief="flat", padding=(8, 8))
        st.map("Treeview", background=[("selected", SEL)], foreground=[("selected", TXT)])
        st.configure("TCombobox", fieldbackground=PN, background=PN, foreground=TXT, padding=7)
        st.map("TCombobox", fieldbackground=[("readonly", PN)], foreground=[("readonly", TXT)])
        st.configure("Vertical.TScrollbar", background=PN, troughcolor=BG, bordercolor=BG, arrowcolor=NEON)
    def btn(s, p, t, cmd, cor=None):
        cor = cor or NEON
        return tk.Button(p, text=t, command=cmd, bg="#14233a", fg=cor,
                         activebackground=cor, activeforeground="#07111f", relief="flat",
                         bd=0, padx=14, pady=9, font=("Segoe UI", 9, "bold"), cursor="hand2",
                         highlightthickness=1, highlightbackground="#263b59")
    def lbl(s, p, t="", cor=None, f=("Segoe UI", 10)):
        return tk.Label(p, text=t, bg=BG, fg=cor or TXT, font=f, anchor="w", justify="left")
    def chk(s, p, t, chave, cb=None):
        if not hasattr(s, "vars"): s.vars = {}
        v = s.vars.get(chave) or s.vars.setdefault(chave, tk.BooleanVar(value=s.cfg[chave]))
        def a():
            s.cfg[chave] = v.get(); salvar(s.cfg)
            if cb: cb()
        return tk.Checkbutton(p, text=t, variable=v, command=a, bg=BG, fg=TXT, selectcolor=PN, activebackground=BG, activeforeground=NEON)
    def build(s):
        # Estrutura principal: barra superior + navegacao lateral + paginas
        s.nb = tk.Frame(s.root, bg=BG)
        s.nb.pack(fill="both", expand=True)
        s.banner()
        shell = tk.Frame(s.nb, bg=BG); shell.pack(fill="both", expand=True)
        side = tk.Frame(shell, bg="#0b1220", width=238); side.pack(side="left", fill="y"); side.pack_propagate(False)
        tk.Label(side, text="CENTRAL DE CONTROLE", bg="#0a1424", fg="#7186a6",
                 font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x", padx=18, pady=(22, 12))
        content = tk.Frame(shell, bg=BG); content.pack(side="left", fill="both", expand=True, padx=(0, 18), pady=(14, 16))
        head = tk.Frame(content, bg=BG); head.pack(fill="x", pady=(0, 12))
        s.page_title = tk.Label(head, text="Visao geral", bg=BG, fg=TXT,
                                font=("Segoe UI", 21, "bold"), anchor="w")
        s.page_title.pack(side="left")
        tk.Label(head, text="BOOSTRAM PRO 3.0.1  /  ULTIMATE GAMING SUITE", bg=BG, fg="#7186a6",
                 font=("Segoe UI", 8, "bold")).pack(side="right", pady=9)
        pages = {n: tk.Frame(content, bg=BG) for n in ["Painel", "BoostRAM AI", "Security Center", "Vigia", "Perfis", "Jogo e FPS", "Red Dead", "Diagnostico", "Disco", "Sessoes", "Hardware", "Inicializacao", "Benchmark", "Otimizacao", "Rede", "Atualizacoes"]}
        s.pages = pages; s.nav_buttons = {}
        nav = [("Painel", "▦", "Dashboard"), ("BoostRAM AI", "✧", "BoostRAM AI"), ("Security Center", "⬡", "Security Center"), ("Jogo e FPS", "◉", "Previsao de FPS"),
               ("Perfis", "▤", "Perfis de apps"), ("Vigia", "◷", "Monitoramento"),
               ("Diagnostico", "⌁", "Diagnostico"), ("Disco", "▱", "Armazenamento"),
               ("Sessoes", "≡", "Historico"), ("Hardware", "▣", "Meu hardware"), ("Inicializacao", "↥", "Inicializacao"), ("Benchmark", "◈", "Benchmark"), ("Otimizacao", "✦", "Recomendacoes"), ("Rede", "⌁", "Network Center"), ("Red Dead", "◆", "Red Dead 2"), ("Atualizacoes", "↻", "Atualizações")]
        for key, glyph, label in nav:
            b = tk.Button(side, text=f" {glyph}    {label}", anchor="w", command=lambda k=key: s.show_page(k),
                          bg="#0b1220", fg="#a7b4cc", activebackground="#19263d", activeforeground=NEON,
                          relief="flat", bd=0, padx=17, pady=12, font=("Segoe UI", 10, "bold"), cursor="hand2")
            b.pack(fill="x", padx=9, pady=2); s.nav_buttons[key] = b
        tk.Frame(side, bg="#20314b", height=1).pack(fill="x", padx=16, pady=18)
        tk.Label(side, text="STATUS DO SISTEMA", bg="#0a1424", fg="#7186a6",
                 font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x", padx=18)
        s.side_status = tk.Label(side, text="● Inicializando", bg="#0a1424", fg=GRN,
                                 font=("Segoe UI", 9, "bold"), anchor="w")
        s.side_status.pack(fill="x", padx=18, pady=(8, 4))
        tk.Label(side, text="Monitoramento em segundo plano", bg="#0a1424", fg="#7186a6",
                 font=("Segoe UI", 8), anchor="w", wraplength=165, justify="left").pack(fill="x", padx=18)

        # Painel inicial redesenhado
        p = pages["Painel"]
        hero = tk.Frame(p, bg="#17152b", highlightthickness=1, highlightbackground="#493d78")
        hero.pack(fill="x", pady=(0, 14))
        tk.Label(hero, text="SEU PC. SEU DESEMPENHO. SEU CONTROLE.", bg="#17152b", fg="#c4b5fd", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=20, pady=(15, 3))
        tk.Label(hero, text="Bem-vindo ao BoostRAM Pro 3.0", bg="#17152b", fg="#ffffff", font=("Segoe UI", 20, "bold")).pack(anchor="w", padx=20)
        tk.Label(hero, text="Monitoramento, diagnósticos, segurança e ferramentas para gaming em um só lugar.", bg="#17152b", fg="#aeb8d0", font=("Segoe UI", 10)).pack(anchor="w", padx=20, pady=(3, 15))
        cards = tk.Frame(p, bg=BG); cards.pack(fill="x", pady=(0, 12))
        c1 = tk.Frame(cards, bg=PN, highlightthickness=1, highlightbackground="#203451")
        c1.pack(side="left", fill="both", expand=True, padx=(0, 7))
        tk.Label(c1, text="MEMORIA RAM", bg=PN, fg="#8296b5", font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=16, pady=(13, 4))
        s.l_ram = tk.Label(c1, text="RAM carregando...", bg=PN, fg=NEON, font=("Segoe UI", 17, "bold"), anchor="w")
        s.l_ram.pack(anchor="w", padx=16, pady=(0, 14))
        c2 = tk.Frame(cards, bg=PN, highlightthickness=1, highlightbackground="#203451")
        c2.pack(side="left", fill="both", expand=True, padx=7)
        tk.Label(c2, text="JOGO DETECTADO", bg=PN, fg="#8296b5", font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=16, pady=(13, 4))
        s.l_jogo = tk.Label(c2, text="Aguardando jogo...", bg=PN, fg=YEL, font=("Segoe UI", 12, "bold"), anchor="w")
        s.l_jogo.pack(anchor="w", padx=16, pady=(2, 17))
        c3 = tk.Frame(cards, bg=PN, highlightthickness=1, highlightbackground="#203451")
        c3.pack(side="left", fill="both", expand=True, padx=(7, 0))
        tk.Label(c3, text="VIGIA", bg=PN, fg="#8296b5", font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=16, pady=(13, 4))
        tk.Label(c3, text="ATIVO  •  3s", bg=PN, fg=GRN, font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=16, pady=(0, 14))
        c4 = tk.Frame(cards, bg=PN, highlightthickness=1, highlightbackground="#203451")
        c4.pack(side="left", fill="both", expand=True, padx=(7, 0))
        tk.Label(c4, text="GPU", bg=PN, fg="#8296b5", font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=16, pady=(13, 4))
        s.l_gpu = tk.Label(c4, text="Detectando...", bg=PN, fg=GRN, font=("Segoe UI", 12, "bold"), anchor="w")
        s.l_gpu.pack(anchor="w", padx=16, pady=(2, 17))

        graph_card = tk.Frame(p, bg=PN, highlightthickness=1, highlightbackground="#203451")
        graph_card.pack(fill="x", pady=(0, 12))
        tk.Label(graph_card, text="DESEMPENHO EM TEMPO REAL", bg=PN, fg=TXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=15, pady=(11, 0))
        s.cv = tk.Canvas(graph_card, height=145, bg=PN, highlightthickness=0)
        s.cv.pack(fill="x", padx=10, pady=(0, 8))
        actions = tk.Frame(p, bg=BG); actions.pack(fill="x", pady=(0, 10))
        for tx, cm, co in [("⚡  Otimizar apps", s.bt_otimizar, NEON),
                           ("Otimizar emergencia", lambda: s.bg(lambda: s.log(f"Total: {s.otimizar(True):.0f} MB liberados")), YEL),
                           ("Limpar temporarios", lambda: s.bg(lambda: s.log(f"Temp: {limpar_temp():.0f} MB removidos")), GRN),
                           ("Fechar apps extras", s.bt_fechar, RED)]:
            s.btn(actions, tx, cm, co).pack(side="left", padx=(0, 7))
        toggles = tk.Frame(p, bg=PN, highlightthickness=1, highlightbackground="#203451")
        toggles.pack(fill="x", pady=(0, 10))
        s.chk(toggles, "Vigia ligado", "vigia").pack(side="left", padx=12, pady=9)
        s.chk(toggles, "Modo jogo automatico", "modo_jogo").pack(side="left", padx=12)
        s.chk(toggles, "Limpar temp ao abrir jogo", "temp_jogo").pack(side="left", padx=12)
        s.chk(toggles, "Tema alternativo", "natal", s.aplica_tema).pack(side="left", padx=12)
        log_card = tk.Frame(p, bg=PN, highlightthickness=1, highlightbackground="#203451")
        log_card.pack(fill="both", expand=True)
        tk.Label(log_card, text="ATIVIDADE RECENTE", bg=PN, fg=TXT, font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=14, pady=(9, 3))
        s.txt = tk.Text(log_card, bg="#0a1424", fg="#a9bdd8", height=8, relief="flat", bd=0,
                        font=("Cascadia Mono", 9), insertbackground=NEON)
        s.txt.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Perfis
        p = pages["Perfis"]
        s.lbl(p, "APPS MONITORADOS", NEON, ("Segoe UI", 10, "bold")).pack(anchor="w", padx=10, pady=(12, 4))
        s.nota(p, "Duplo clique em um processo para ativar ou desativar sua participacao na otimizacao. O BoostRAM nao encerra esses apps automaticamente.")
        s.tv = ttk.Treeview(p, columns=("a", "s"), show="headings", height=14)
        s.tv.heading("a", text="PROCESSO"); s.tv.heading("s", text="OTIMIZAR"); s.tv.column("a", width=460); s.tv.column("s", width=140, anchor="center")
        s.tv.pack(fill="both", expand=True, padx=10, pady=10); s.tv.bind("<Double-1>", s.alterna); s.fill_perfis()
        r = tk.Frame(p, bg=BG); r.pack(fill="x", padx=10, pady=8)
        s.ent = tk.Entry(r, bg=PN, fg=TXT, insertbackground=TXT, width=30, relief="flat", font=("Segoe UI", 10)); s.ent.pack(side="left", ipady=8)
        s.btn(r, "Adicionar .exe", s.add_perfil).pack(side="left", padx=8); s.btn(r, "Remover", s.rem_perfil, RED).pack(side="left")

        # FPS Lab: separa estimativa de captura real informada pelo usuário
        p = pages["Jogo e FPS"]
        intro = tk.Frame(p, bg="#17152b", highlightthickness=1, highlightbackground="#59458f"); intro.pack(fill="x", padx=4, pady=(4, 10))
        tk.Label(intro, text="FPS LAB  /  PERFORMANCE ANALYZER", bg="#17152b", fg="#c4b5fd", font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=16, pady=(12, 3))
        tk.Label(intro, text="Duas coisas diferentes: previsão aproximada do modelo e resultado real medido no jogo. Nunca misturamos os dois.", bg="#17152b", fg="#cbd5e1", font=("Segoe UI", 9), wraplength=900).pack(anchor="w", padx=16, pady=(0, 12))
        s.fps_mode = tk.Frame(p, bg=BG); s.fps_mode.pack(fill="x", padx=8, pady=4)
        pred = tk.LabelFrame(s.fps_mode, text="  1. PREVISÃO (estimativa)  ", bg=PN, fg="#c4b5fd", font=("Segoe UI", 10, "bold"), padx=10, pady=8)
        pred.pack(fill="x", pady=(0, 8)); g=tk.Frame(pred,bg=PN); g.pack(fill="x"); s.cb={}
        for i,(n,vals,dv) in enumerate([("Jogo",["(auto)"]+sorted(NOME2KEY),"(auto)"),("Resolucao",list(RES),"1080p"),("Preset atual",list(PRE),"Medio"),("Meta FPS",["30","45","60","75","100","144","165","240"],"144")]):
            s.lbl(g,n,"#91a6c5",("Segoe UI",9,"bold")).grid(row=0,column=i,sticky="w",padx=6,pady=4)
            c=ttk.Combobox(g,values=vals,width=22 if i==0 else 12,state="readonly"); c.set(dv); c.grid(row=1,column=i,padx=6,pady=(0,8),sticky="ew"); s.cb[n]=c
        row=tk.Frame(pred,bg=PN); row.pack(fill="x")
        s.lbl(row,"Nível GPU (1–10):","#9aacc5").pack(side="left",padx=(4,3)); s.sg=tk.Spinbox(row,from_=1,to=10,width=4,bg="#0a1424",fg=TXT,relief="flat"); s.sg.pack(side="left",padx=3)
        s.lbl(row,"Nível CPU (1–10):","#9aacc5").pack(side="left",padx=(12,3)); s.sc=tk.Spinbox(row,from_=1,to=10,width=4,bg="#0a1424",fg=TXT,relief="flat"); s.sc.pack(side="left",padx=3)
        s.btn(row,"Calcular estimativa",s.calcular,NEON).pack(side="left",padx=12)
        s.pred_out=tk.Text(pred,bg="#0a1424",fg=TXT,relief="flat",font=("Segoe UI",10),height=7,wrap="word",padx=12,pady=9); s.pred_out.pack(fill="x",pady=(9,2))
        real=tk.LabelFrame(s.fps_mode,text="  2. RESULTADO REAL DA PARTIDA  ",bg=PN,fg="#5eead4",font=("Segoe UI",10,"bold"),padx=10,pady=8)
        real.pack(fill="x",pady=(0,8))
        tk.Label(real,text="Insira os números obtidos no jogo ou em uma ferramenta de captura. Isso registra uma medição informada, não uma leitura automática do BoostRAM.",bg=PN,fg="#aeb8d0",font=("Segoe UI",9),wraplength=900,justify="left").pack(anchor="w",pady=(0,8))
        rr=tk.Frame(real,bg=PN); rr.pack(fill="x")
        s.fr_game=ttk.Combobox(rr,values=sorted(NOME2KEY),width=24,state="readonly"); s.fr_game.set("Valorant"); s.fr_game.pack(side="left",padx=4)
        s.fr_avg=tk.Entry(rr,width=9,bg="#0a1424",fg=TXT,insertbackground=TXT,relief="flat"); s.fr_avg.insert(0,"FPS médio"); s.fr_avg.pack(side="left",padx=4,ipady=7)
        s.fr_low=tk.Entry(rr,width=9,bg="#0a1424",fg=TXT,insertbackground=TXT,relief="flat"); s.fr_low.insert(0,"1% low"); s.fr_low.pack(side="left",padx=4,ipady=7)
        s.fr_note=tk.Entry(rr,bg="#0a1424",fg=TXT,insertbackground=TXT,relief="flat"); s.fr_note.insert(0,"Observação (opcional)"); s.fr_note.pack(side="left",fill="x",expand=True,padx=4,ipady=7)
        s.btn(rr,"Salvar medição",s.save_fps_measure,GRN).pack(side="left",padx=4)
        s.fps_history=tk.Text(real,bg="#0a1424",fg="#dbeafe",relief="flat",font=("Segoe UI",9),height=5,wrap="word",padx=10,pady=8); s.fps_history.pack(fill="x",pady=(8,0))
        s.fps_history.insert("end","Ainda não há medições salvas nesta sessão.\n")
        tk.Label(p,text="IMPORTANTE: o estimador usa um modelo genérico e não conhece todos os detalhes do seu PC/jogo. Para FPS real automático, será necessário integrar uma ferramenta de captura de frametimes como PresentMon e validar a compatibilidade no seu Windows.",bg=BG,fg="#fbbf24",font=("Segoe UI",9),wraplength=950,justify="left").pack(anchor="w",padx=12,pady=5)

        # Diagnostico
        p = pages["Diagnostico"]; r = tk.Frame(p, bg=BG); r.pack(fill="x", padx=8, pady=10)
        s.btn(r, "Executar diagnostico", s.bt_diag).pack(side="left"); s.btn(r, "Resolver selecionado", s.resolver, GRN).pack(side="left", padx=8)
        s.dv = ttk.Treeview(p, columns=("n", "p", "s"), show="headings", height=11)
        for c, tx, w in [("n", "NIVEL", 80), ("p", "PROBLEMA", 390), ("s", "RECOMENDACAO", 420)]: s.dv.heading(c, text=tx); s.dv.column(c, width=w)
        s.dv.pack(fill="both", expand=True, padx=8, pady=8); s.acoes = {}
        s.hwl = tk.Label(p, bg=PN, fg=TXT, justify="left", anchor="w", font=("Cascadia Mono", 9), padx=12, pady=10); s.hwl.pack(fill="x", padx=8, pady=8)

        # Disco e sessoes
        p = pages["Disco"]; s.btn(p, "Analisar armazenamento", s.bt_disco).pack(anchor="w", padx=8, pady=10)
        s.dk = ttk.Treeview(p, columns=("p", "t"), show="headings", height=16); s.dk.heading("p", text="PASTA / ARQUIVO"); s.dk.heading("t", text="TAMANHO")
        s.dk.column("p", width=650); s.dk.column("t", width=130, anchor="e"); s.dk.pack(fill="both", expand=True, padx=8)
        p = pages["Sessoes"]; s.ss = tk.Text(p, bg=PN, fg=TXT, relief="flat", font=("Cascadia Mono", 9), padx=12, pady=12); s.ss.pack(fill="both", expand=True, padx=8, pady=8); s.ler_sessoes()
        s.build_vigia(pages["Vigia"]); s.build_rdr(pages["Red Dead"])
        s.build_hardware(pages["Hardware"])
        s.build_startup(pages["Inicializacao"])
        s.build_benchmark(pages["Benchmark"])
        s.build_optimizer(pages["Otimizacao"])
        s.build_network(pages["Rede"])
        s.build_ai(pages["BoostRAM AI"])
        s.build_security(pages["Security Center"])
        s.build_updates(pages["Atualizacoes"])
        s.show_page("Painel")

    # --- BOOSTRAM AI: copiloto tecnico local com contexto real do computador ---
    def build_ai(s, p):
        hero = tk.Frame(p, bg="#17152b", highlightthickness=1, highlightbackground="#59458f")
        hero.pack(fill="x", padx=4, pady=(4, 10))
        tk.Label(hero, text="✦  BOOSTRAM AI  /  PC COPILOT", bg="#17152b", fg="#c4b5fd", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=18, pady=(13, 3))
        tk.Label(hero, text="Converse sobre seu computador. A IA consulta dados reais antes de orientar.", bg="#17152b", fg="#ffffff", font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=18)
        tk.Label(hero, text="Diagnóstico de hardware, Windows, jogos, travamentos, rede e segurança. A análise local não é um modelo generativo remoto.", bg="#17152b", fg="#aeb8d0", font=("Segoe UI", 9), wraplength=900).pack(anchor="w", padx=18, pady=(4, 12))
        quick = tk.Frame(p, bg=BG); quick.pack(fill="x", padx=6, pady=(2, 6))
        for label, prompt in [("Diagnosticar meu PC", "Faça um diagnóstico completo do meu PC"), ("Gargalo em jogos", "Analise gargalos para jogos"), ("PC lento", "Meu PC está lento"), ("Travamentos", "Investigue possíveis travamentos e reinicializações"), ("Segurança", "Verifique minha segurança")]:
            s.btn(quick, label, lambda q=prompt: s.ai_answer(q), "#c4b5fd").pack(side="left", padx=(0, 5))
        s.ai_output = tk.Text(p, bg="#0b1220", fg="#dbeafe", insertbackground=TXT, relief="flat", wrap="word", font=("Segoe UI", 10), padx=18, pady=14)
        s.ai_output.pack(fill="both", expand=True, padx=6, pady=(4, 8))
        s.ai_output.insert("end", "BOOSTRAM AI • PRONTO\n\nPode perguntar naturalmente, por exemplo:\n• Minha GTX 1070 está sendo limitada pelo processador?\n• Por que meu PC reinicia durante os jogos?\n• O que está consumindo minha RAM agora?\n• Como melhorar a estabilidade do Valorant?\n\nQuando você pedir uma análise, vou consultar CPU, GPU disponível, RAM, disco e processos. Não vou inventar temperatura ou FPS quando o sensor não fornecer esses dados.\n")
        row = tk.Frame(p, bg=BG); row.pack(fill="x", padx=6, pady=(0, 8))
        s.ai_entry = tk.Entry(row, bg=PN, fg=TXT, insertbackground=TXT, relief="flat", font=("Segoe UI", 11))
        s.ai_entry.pack(side="left", fill="x", expand=True, ipady=11, padx=(0, 8))
        s.ai_entry.insert(0, "Pergunte sobre seu PC...")
        s.ai_entry.bind("<Return>", lambda _e: s.ai_ask())
        s.btn(row, "Enviar pergunta  ➤", s.ai_ask, NEON).pack(side="right")

    def ai_ask(s):
        q = s.ai_entry.get().strip()
        if q:
            s.ai_entry.delete(0, "end")
            s.ai_answer(q)

    def ai_answer(s, question):
        s.ai_output.insert("end", "\n\nVOCÊ: " + question + "\nBOOSTRAM AI: analisando os dados do computador...\n")
        s.ai_output.see("end")
        def work():
            q = question.lower()
            vm = psutil.virtual_memory(); cpu = psutil.cpu_percent(interval=0.6)
            root = os.getenv("SystemDrive", "C:") + "\\"
            try: disk = psutil.disk_usage(root)
            except Exception: disk = None
            hw = hardware()
            gpu_raw = sh(["nvidia-smi", "--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"], 4)
            gpu_lines = gpu_raw.splitlines() if gpu_raw else []
            procs=[]
            for proc in psutil.process_iter(["name", "memory_info", "cpu_percent"]):
                try:
                    mi=proc.info.get("memory_info")
                    if mi: procs.append((mi.rss, proc.info.get("name") or "processo"))
                except Exception: pass
            procs.sort(reverse=True)
            out=[f"VOCÊ: {question}", "", "BOOSTRAM AI • CONTEXTO COLETADO AGORA", "─"*58,
                 f"Processador: {hw.get('cpu') or 'Não identificado'} ({hw.get('nuc','N/D')})",
                 f"Placa de vídeo: {hw.get('gpu') or 'Não identificada'}",
                 f"Memória RAM: {vm.total/2**30:.1f} GB total | {vm.percent:.0f}% em uso ({vm.used/2**30:.1f} GB)",
                 f"CPU no momento da leitura: {cpu:.0f}%"]
            if gpu_lines: out.append("GPU NVIDIA: " + gpu_lines[0])
            else: out.append("GPU: telemetria NVIDIA indisponível (pode ser GPU não NVIDIA ou driver sem nvidia-smi).")
            if disk: out.append(f"Disco do Windows: {disk.percent:.0f}% ocupado | {disk.free/2**30:.1f} GB livres")
            out += ["", "MINHA LEITURA"]
            findings=[]
            if vm.percent >= 90: findings.append("A RAM está sob pressão alta neste instante. Veja os maiores consumidores abaixo; não encerre processos do Windows.")
            elif vm.percent >= 80: findings.append("O uso de RAM está elevado. Pode causar paginação se continuar subindo durante jogos.")
            else: findings.append("A RAM não parece ser o gargalo principal nesta amostra isolada.")
            if cpu >= 90: findings.append("A CPU está muito ocupada nesta amostra. Compare com o uso da GPU durante o jogo para investigar gargalo.")
            if disk and disk.percent >= 90: findings.append("O disco do Windows está quase cheio; isso pode prejudicar atualizações e carregamentos.")
            if gpu_lines:
                try:
                    vals=[x.strip() for x in gpu_lines[0].split(',')]
                    if len(vals)>=3 and float(vals[1])>=85: findings.append(f"A GPU reporta {vals[1]}°C. Verifique ventilação e comportamento sob carga; uma leitura isolada não confirma superaquecimento.")
                except Exception: pass
            if not gpu_lines: findings.append("Não consigo concluir se há gargalo de GPU sem telemetria compatível e uma captura durante o jogo.")
            out += ["• "+x for x in findings]
            if any(w in q for w in ["jogo","fps","gaming","valorant","gargalo","desempenho"]):
                out += ["", "ANÁLISE PARA JOGOS", "• Faça uma captura durante uma partida: uso de CPU/GPU, FPS médio, 1% low e frametime.", "• GPU perto de 95–100% costuma indicar limite gráfico; CPU saturada com GPU baixa pode indicar limite de CPU, mas depende do jogo e da cena.", "• Não vou prometer aumento de FPS com limpeza de RAM: isso depende do gargalo real."]
            if any(w in q for w in ["lento","travando","travamento","crash","reinicia","reiniciando","desliga"]):
                events=ps("Get-WinEvent -FilterHashtable @{LogName='System';Id=41,1001,6008;StartTime=(Get-Date).AddDays(-7)} -MaxEvents 8 -ErrorAction SilentlyContinue | % { $_.TimeCreated.ToString('dd/MM HH:mm')+' | ID '+$_.Id+' | '+$_.ProviderName }")
                out += ["", "INVESTIGAÇÃO DE FALHAS (ÚLTIMOS 7 DIAS)", events or "Não encontrei eventos 41/1001/6008 recentes ou não foi possível consultar o log.", "Esses eventos ajudam a direcionar a investigação, mas não identificam sozinhos a peça defeituosa."]
            if any(w in q for w in ["virus","antivirus","seguranca","malware","proteção"]):
                status=ps("Get-MpComputerStatus | Select-Object AntivirusEnabled,RealTimeProtectionEnabled,AntivirusSignatureLastUpdated | Format-List", 15)
                out += ["", "SEGURANÇA", status or "Não foi possível consultar o Microsoft Defender. Abra Segurança do Windows para confirmar.", "O BoostRAM usa o mecanismo do Defender; não se apresenta como antivírus independente nem desativa a proteção."]
            out += ["", "PROCESSOS QUE MAIS USAM RAM"]
            out += [f"• {name}: {mem/2**20:.0f} MB" for mem,name in procs[:7]] or ["• Lista indisponível."]
            out += ["", "PRÓXIMO PASSO", "Se você me disser em qual jogo/situação isso acontece, posso cruzar essa informação com os dados acima. Leituras são instantâneos; temperatura e FPS só aparecem quando uma fonte compatível os fornece."]
            s.ai_output.insert("end", "\n\n"+"\n".join(out)+"\n")
            s.ai_output.see("end")
        s.bg(work)

    # --- Security Center: interface de controle do Microsoft Defender ---
    def build_security(s, p):
        hero = tk.Frame(p, bg="#10251f", highlightthickness=1, highlightbackground="#1d6b55")
        hero.pack(fill="x", padx=4, pady=(4, 12))
        tk.Label(hero, text="⬡  SECURITY CENTER", bg="#10251f", fg="#5eead4", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=18, pady=(14, 3))
        tk.Label(hero, text="Proteção integrada ao Microsoft Defender", bg="#10251f", fg="#ffffff", font=("Segoe UI", 17, "bold")).pack(anchor="w", padx=18)
        tk.Label(hero, text="O BoostRAM consulta e aciona o antivírus nativo do Windows. Não desativa o Defender nem finge possuir um motor antivírus próprio.", bg="#10251f", fg="#b5d7ce", font=("Segoe UI", 9), wraplength=900).pack(anchor="w", padx=18, pady=(4, 14))
        row = tk.Frame(p, bg=BG); row.pack(fill="x", padx=8, pady=8)
        s.btn(row, "Verificar proteção", s.security_status, GRN).pack(side="left", padx=(0, 8))
        s.btn(row, "Verificação rápida", lambda: s.security_scan("QuickScan"), NEON).pack(side="left", padx=8)
        s.btn(row, "Verificação completa", lambda: s.security_scan("FullScan"), YEL).pack(side="left", padx=8)
        s.btn(row, "Histórico de ameaças", s.security_threats, "#fbbf24").pack(side="left", padx=8)
        s.btn(row, "Atualizar definições", s.security_update, "#c4b5fd").pack(side="left", padx=8)
        s.btn(row, "Abrir Segurança do Windows", lambda: os.system("start windowsdefender:"), "#c4b5fd").pack(side="left", padx=8)
        s.security_output = tk.Text(p, bg="#0b1220", fg="#dbeafe", relief="flat", wrap="word", font=("Segoe UI", 10), padx=18, pady=16)
        s.security_output.pack(fill="both", expand=True, padx=8, pady=8)
        s.security_output.insert("end", "STATUS DE SEGURANÇA\n\nClique em 'Verificar proteção' para consultar o Microsoft Defender.\n\nAs verificações são executadas pelo mecanismo de segurança do Windows. O resultado depende da configuração e das permissões do sistema.")

    def security_status(s):
        def work():
            cmd = "Get-MpComputerStatus | Select-Object AntivirusEnabled,RealTimeProtectionEnabled,AntivirusSignatureLastUpdated,QuickScanAge,FullScanAge | Format-List"
            out = ps(cmd, 25)
            if not out.strip(): out = "Não foi possível consultar o Microsoft Defender. Ele pode estar indisponível, gerenciado por outra solução ou exigir permissões. Abra Segurança do Windows para conferir."
            s.ui(lambda: (s.security_output.delete("1.0", "end"), s.security_output.insert("end", "MICROSOFT DEFENDER • STATUS\n\n" + out + "\n\nO BoostRAM não altera nem desativa as proteções do Windows.")))
        s.bg(work)

    def security_scan(s, scan_type):
        label = "rápida" if scan_type == "QuickScan" else "completa"
        if not messagebox.askyesno("Microsoft Defender", f"Iniciar uma verificação {label} usando o Microsoft Defender? A verificação pode deixar o PC mais ocupado."):
            return
        def work():
            out = ps(f"Start-MpScan -ScanType {scan_type}; 'Comando de verificação enviado ao Microsoft Defender.'", 20)
            msg = out.strip() or "O Windows não retornou confirmação. Confira o andamento no aplicativo Segurança do Windows."
            s.ui(lambda: (s.security_output.insert("end", "\n\n" + msg), messagebox.showinfo("Security Center", "Solicitação enviada. Confira o andamento e os resultados na Segurança do Windows.")))
        s.bg(work)

    def security_threats(s):
        def work():
            out=ps("Get-MpThreatDetection | Select-Object InitialDetectionTime,ThreatID,ActionSuccess,Resources | Format-List",25)
            if not out.strip(): out="O Defender não reportou detecções no histórico consultável ou o histórico não está disponível. Confira Proteção contra vírus e ameaças no Windows Security."
            s.ui(lambda: (s.security_output.delete("1.0","end"),s.security_output.insert("end","HISTÓRICO DE DETECÇÕES DO DEFENDER\n\n"+out)))
        s.bg(work)

    def security_update(s):
        if not messagebox.askyesno("Atualização de segurança","Solicitar ao Microsoft Defender a atualização das definições de segurança?"): return
        def work():
            out=ps("Update-MpSignature; Get-MpComputerStatus | Select-Object AntivirusSignatureLastUpdated | Format-List",45)
            s.ui(lambda: (s.security_output.insert("end","\n\nATUALIZAÇÃO DE DEFINIÇÕES\n"+(out or "O Windows não retornou detalhes. Confira Segurança do Windows."))))
        s.bg(work)

    # --- Atualizador oficial via GitHub Releases ---
    def build_updates(s, p):
        hero = tk.Frame(p, bg="#111b2d", highlightthickness=1, highlightbackground="#294363")
        hero.pack(fill="x", padx=10, pady=(10, 14))
        tk.Label(hero, text="ATUALIZAÇÕES DO BOOSTRAM", bg="#111b2d", fg=NEON,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=18, pady=(15, 4))
        tk.Label(hero, text="Mantenha o programa atualizado sem substituir arquivos manualmente.",
                 bg="#111b2d", fg=TXT, font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=18)
        tk.Label(hero, text="As versões são consultadas no GitHub Releases. A instalação final pede sua confirmação.",
                 bg="#111b2d", fg="#9aacc5", font=("Segoe UI", 9)).pack(anchor="w", padx=18, pady=(4, 15))
        info = tk.Frame(p, bg=PN, highlightthickness=1, highlightbackground="#203451")
        info.pack(fill="x", padx=10, pady=5)
        s.update_installed = tk.Label(info, text=f"VERSÃO INSTALADA   {APP_VERSION}", bg=PN, fg=TXT,
                                      font=("Segoe UI", 12, "bold"))
        s.update_installed.pack(anchor="w", padx=16, pady=(14, 6))
        s.update_latest = tk.Label(info, text="ÚLTIMA VERSÃO   Ainda não verificada", bg=PN, fg=NEON,
                                   font=("Segoe UI", 11, "bold"))
        s.update_latest.pack(anchor="w", padx=16, pady=5)
        s.update_status = tk.Label(info, text="Pronto para verificar atualizações.", bg=PN, fg="#9aacc5",
                                   font=("Segoe UI", 9), wraplength=850, justify="left")
        s.update_status.pack(anchor="w", padx=16, pady=(5, 14))
        actions = tk.Frame(p, bg=BG); actions.pack(fill="x", padx=10, pady=12)
        s.update_check_btn = s.btn(actions, "↻  Verificar atualizações", s.check_updates)
        s.update_check_btn.pack(side="left", padx=(0, 8))
        s.update_install_btn = s.btn(actions, "⬇  Baixar e instalar", s.install_update, GRN)
        s.update_install_btn.pack(side="left"); s.update_install_btn.configure(state="disabled")
        s.update_notes = tk.Text(p, height=13, bg=PN, fg=TXT, relief="flat", wrap="word",
                                 font=("Segoe UI", 9), padx=14, pady=12, insertbackground=TXT)
        s.update_notes.pack(fill="both", expand=True, padx=10, pady=(4, 10))
        s.update_notes.insert("end", "COMO FUNCIONA\n1. O BoostRAM consulta a versão mais recente publicada no GitHub.\n2. Você confere as notas e inicia o download.\n3. O instalador é aberto para você confirmar a instalação.\n\nREPOSITÓRIO CONFIGURADO\n" + f"https://github.com/{GITHUB_OWNER}/{GITHUB_REPO}\n\n" + "O repositório precisa ser público e conter uma Release com o instalador .exe.\nPara verificação de integridade, publique também o SHA-256 no campo digest do ativo (quando suportado pela API) ou um arquivo .sha256.")
        s.update_notes.configure(state="disabled")
        s.latest_release = None

    def _github_json(s):
        req = urllib.request.Request(GITHUB_RELEASE_API, headers={"Accept":"application/vnd.github+json", "User-Agent":"BoostRAM-Pro-Updater", "X-GitHub-Api-Version":"2022-11-28"})
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read().decode("utf-8"))

    def check_updates(s):
        s.update_check_btn.configure(state="disabled")
        s.update_status.configure(text="Consultando GitHub Releases...", fg=YEL)
        def work():
            try:
                data = s._github_json()
                tag = str(data.get("tag_name", "")).strip()
                version = tag.lstrip("vV")
                assets = data.get("assets", [])
                installer = next((a for a in assets if str(a.get("name", "")).lower().endswith(".exe") and "setup" in str(a.get("name", "")).lower()), None)
                if installer is None:
                    installer = next((a for a in assets if str(a.get("name", "")).lower().endswith(".exe")), None)
                if not installer:
                    raise ValueError("A Release existe, mas não encontrei um instalador .exe nos arquivos anexados.")
                def ver(v):
                    nums = re.findall(r"\d+", v)
                    return tuple(int(x) for x in nums[:4]) if nums else (0,)
                newer = ver(version) > ver(APP_VERSION)
                s.latest_release = {"version":version, "tag":tag, "asset":installer, "body":data.get("body", "Sem notas de versão."), "html_url":data.get("html_url", "")}
                def done():
                    s.update_latest.configure(text=f"ÚLTIMA VERSÃO   {version}" + ("  •  NOVA VERSÃO DISPONÍVEL" if newer else "  •  VOCÊ ESTÁ ATUALIZADO"), fg=GRN if newer else NEON)
                    s.update_status.configure(text=("Uma atualização está disponível. Confira as notas e clique em Baixar e instalar." if newer else "Nenhuma versão mais recente encontrada."), fg=GRN if newer else TXT)
                    s.update_install_btn.configure(state="normal" if newer else "disabled")
                    s.update_notes.configure(state="normal"); s.update_notes.delete("1.0", "end")
                    s.update_notes.insert("end", f"RELEASE {tag}\n{data.get('html_url','')}\n\nNOTAS DA VERSÃO\n{data.get('body') or 'Sem notas de versão.'}\n\nARQUIVO\n{installer.get('name')}\nTamanho: {installer.get('size', 0)/1024/1024:.1f} MB")
                    s.update_notes.configure(state="disabled")
                s.ui(done)
            except urllib.error.HTTPError as e:
                msg = "O repositório ainda não existe, está privado ou não tem nenhuma Release publicada." if e.code in (403,404) else f"GitHub respondeu com erro HTTP {e.code}."
                s.ui(lambda: s.update_status.configure(text=msg, fg=RED))
            except Exception as e:
                msg = f"Não foi possível verificar: {e}"
                s.ui(lambda: s.update_status.configure(text=msg, fg=RED))
            finally:
                s.ui(lambda: s.update_check_btn.configure(state="normal"))
        threading.Thread(target=work, daemon=True).start()

    def install_update(s):
        release = s.latest_release
        if not release: return
        asset = release["asset"]
        if not messagebox.askyesno("Instalar atualização", f"Baixar {asset.get('name')} da versão {release['version']} e abrir o instalador?\n\nFeche jogos e trabalhos em andamento antes de continuar."):
            return
        s.update_install_btn.configure(state="disabled")
        s.update_status.configure(text="Baixando instalador...", fg=YEL)
        def work():
            try:
                url = asset.get("browser_download_url")
                if not url: raise ValueError("O GitHub não forneceu o endereço do instalador.")
                dest = Path(tempfile.gettempdir()) / str(asset.get("name", "BoostRAM_Update.exe"))
                req = urllib.request.Request(url, headers={"User-Agent":"BoostRAM-Pro-Updater"})
                h = hashlib.sha256(); total = 0
                with urllib.request.urlopen(req, timeout=60) as response, open(dest, "wb") as f:
                    while True:
                        chunk = response.read(1024*256)
                        if not chunk: break
                        f.write(chunk); h.update(chunk); total += len(chunk)
                if asset.get("size") and total != int(asset["size"]):
                    raise ValueError("O tamanho baixado não corresponde ao informado pelo GitHub. Download cancelado.")
                digest = asset.get("digest") or ""
                if digest.startswith("sha256:") and h.hexdigest().lower() != digest.split(":",1)[1].lower():
                    raise ValueError("Falha na verificação SHA-256. O instalador não será aberto.")
                verified = digest.startswith("sha256:")
                def launch():
                    status = "SHA-256 conferido. " if verified else "GitHub não forneceu SHA-256 para este arquivo; tamanho conferido. "
                    s.update_status.configure(text=status + "Download concluído. Abrindo o instalador...", fg=GRN if verified else YEL)
                    try:
                        os.startfile(str(dest))
                    except Exception as ex:
                        s.update_status.configure(text=f"Download concluído em {dest}, mas não consegui abrir: {ex}", fg=RED)
                    else:
                        s.update_status.configure(text="Instalador aberto. Siga as etapas na tela para concluir a atualização.", fg=GRN)
                s.ui(launch)
            except Exception as e:
                msg = f"Falha no download: {e}"
                s.ui(lambda: s.update_status.configure(text=msg, fg=RED))
            finally:
                s.ui(lambda: s.update_install_btn.configure(state="normal"))
        threading.Thread(target=work, daemon=True).start()

    def show_page(s, key):
        for frame in s.pages.values(): frame.pack_forget()
        s.pages[key].pack(fill="both", expand=True)
        s.page_title.config(text={"Painel":"Dashboard", "BoostRAM AI":"Assistente inteligente do seu PC", "Security Center":"Central de seguranca do Windows", "Jogo e FPS":"FPS Lab / Performance Analyzer", "Perfis":"Perfis de aplicativos",
                                  "Vigia":"Monitoramento automatico", "Diagnostico":"Diagnostico do sistema", "Disco":"Analise de armazenamento",
                                  "Sessoes":"Historico de partidas", "Hardware":"Visao completa do hardware", "Inicializacao":"Programas com o Windows", "Benchmark":"Testes de desempenho", "Otimizacao":"Recomendacoes inteligentes", "Rede":"Network Center / Diagnostico de conexao", "Red Dead":"Red Dead Redemption 2", "Atualizacoes":"Atualizações do BoostRAM Pro"}.get(key, key))
        for name, b in s.nav_buttons.items():
            active = name == key
            b.configure(bg="#202044" if active else "#0b1220", fg=NEON if active else "#9aacc5",
                        highlightbackground="#00d4ff" if active else "#0a1424")
    def aplica_tema(s):
        novo = TEMAS[bool(s.cfg["natal"])]
        if novo is s.tema: return
        mapa = {s.tema[k]: novo[k] for k in novo}
        globals().update(novo); s.tema = novo
        s.root.title("BoostRAM Pro 3.0.1 | Ultimate Gaming Suite")
        s.recolor(s.root, mapa); s.root.configure(bg=BG); s.estilo(); s.bn.destroy(); s.banner()
    def recolor(s, w, mapa):
        for op in ("bg", "fg", "activebackground", "activeforeground", "selectcolor", "insertbackground", "troughcolor", "highlightbackground"):
            try:
                v = str(w.cget(op))
                if v in mapa: w.configure(**{op: mapa[v]})
            except Exception: pass
        for c in w.winfo_children(): s.recolor(c, mapa)
    def setcfg(s, k, v): s.cfg[k] = v; salvar(s.cfg)
    def nota(s, p, t):
        l = s.lbl(p, t); l.config(wraplength=880); l.pack(anchor="w", padx=10, pady=2)
    def slider(s, p, texto, chave, a, b):
        f = tk.Frame(p, bg=BG); f.pack(fill="x", padx=10, pady=1); s.lbl(f, texto).pack(side="left")
        sc = tk.Scale(f, from_=a, to=b, orient="horizontal", length=320, bg=BG, fg=TXT, troughcolor=PN, highlightthickness=0,
                      activebackground=NEON, command=lambda v: s.setcfg(chave, int(float(v))))
        sc.set(s.cfg[chave]); sc.pack(side="left", padx=8)
    def build_vigia(s, p):
        s.lbl(p, "Controle do Vigia (fica de olho na RAM e nos jogos em segundo plano)", NEON, ("Segoe UI", 11, "bold")).pack(anchor="w", padx=10, pady=(10, 2))
        s.l_vig = s.lbl(p, "", YEL); s.l_vig.pack(anchor="w", padx=10)
        r = tk.Frame(p, bg=BG); r.pack(fill="x", padx=10, pady=4)
        s.chk(r, "Vigia ligado", "vigia").pack(side="left"); s.chk(r, "Modo jogo automatico", "modo_jogo").pack(side="left", padx=10)
        s.btn(r, "Verificar agora", s.vig_agora).pack(side="left", padx=6)
        s.slider(p, "Limite de RAM (%) para agir:", "limite_ram", 50, 95)
        s.slider(p, "Tempo minimo entre otimizacoes (s):", "intervalo", 5, 120)
        s.slider(p, "Otimizacao total acima do limite + (%):", "extra_total", 3, 20)
        for t, k in [("Otimizar os apps dos Perfis quando a RAM passar do limite", "trim_perfis"),
                     ("Otimizacao total em emergencia (RAM acima do limite + margem)", "trim_total"),
                     ("Ao jogar: prioridade alta para o jogo", "prio_jogo"), ("Ao jogar: baixar prioridade dos apps de segundo plano", "prio_bg"),
                     ("Ao jogar: ativar plano Alto desempenho", "plano"), ("Ao jogar: limpar temporarios", "temp_jogo")]:
            s.chk(p, t, k).pack(anchor="w", padx=10)
        s.lbl(p, "Jogos extras que o vigia deve reconhecer (nome do .exe):", NEON).pack(anchor="w", padx=10, pady=(10, 2))
        r = tk.Frame(p, bg=BG); r.pack(fill="x", padx=10)
        s.ex = tk.Entry(r, bg=PN, fg=TXT, insertbackground=TXT, width=24); s.ex.pack(side="left")
        s.ext = ttk.Combobox(r, values=sorted(NOME2KEY), width=22, state="readonly"); s.ext.set("Valorant"); s.ext.pack(side="left", padx=6)
        s.btn(r, "Adicionar", s.add_extra).pack(side="left"); s.btn(r, "Remover", s.rem_extra, RED).pack(side="left", padx=6)
        s.xv = ttk.Treeview(p, columns=("e", "j"), show="headings", height=4); s.xv.heading("e", text="Executavel"); s.xv.heading("j", text="Tratar como")
        s.xv.pack(fill="x", padx=10, pady=6); s.fill_extra()
    def build_hardware(s, p):
        s.nota(p, "INFORMACOES DETECTADAS AUTOMATICAMENTE • Os sensores dependem dos drivers e do suporte do Windows.")
        s.hw_box = tk.Label(p, text="Coletando informacoes...", bg=PN, fg=TXT, justify="left", anchor="nw",
                            font=("Cascadia Mono", 9), padx=16, pady=14)
        s.hw_box.pack(fill="x", padx=8, pady=8)
        row = tk.Frame(p, bg=BG); row.pack(fill="x", padx=8, pady=5)
        s.btn(row, "Atualizar hardware", s.refresh_hardware).pack(side="left")
        s.btn(row, "Ver saude dos discos", s.refresh_disk_health).pack(side="left", padx=8)
        s.disk_tree = ttk.Treeview(p, columns=("name", "type", "health", "size"), show="headings", height=8)
        for col, title, width in [("name", "UNIDADE", 260), ("type", "TIPO", 120), ("health", "SAUDE", 150), ("size", "CAPACIDADE", 140)]:
            s.disk_tree.heading(col, text=title); s.disk_tree.column(col, width=width)
        s.disk_tree.pack(fill="both", expand=True, padx=8, pady=8)
        s.refresh_hardware()

    def build_startup(s, p):
        s.nota(p, "Veja os programas configurados para iniciar com o Windows. A lista e informativa; para desativar itens, o Windows abre a tela oficial de aplicativos de inicializacao.")
        r = tk.Frame(p, bg=BG); r.pack(fill="x", padx=8, pady=8)
        s.btn(r, "Atualizar lista", s.refresh_startup).pack(side="left")
        s.btn(r, "Abrir configuracoes do Windows", lambda: os.startfile("ms-settings:startupapps")).pack(side="left", padx=8)
        s.start_tree = ttk.Treeview(p, columns=("name", "command", "location"), show="headings", height=13)
        for col, title, width in [("name", "APLICATIVO", 190), ("command", "COMANDO", 470), ("location", "ORIGEM", 180)]:
            s.start_tree.heading(col, text=title); s.start_tree.column(col, width=width)
        s.start_tree.pack(fill="both", expand=True, padx=8, pady=8)
        s.auto_var = tk.BooleanVar(value=bool(s.cfg.get("autostart", False)))
        tk.Checkbutton(p, text="Iniciar BoostRAM com o Windows (em segundo plano, sem solicitar administrador)",
                       variable=s.auto_var, command=s.toggle_autostart, bg=BG, fg=TXT, selectcolor=PN,
                       activebackground=BG, activeforeground=NEON).pack(anchor="w", padx=12, pady=8)
        s.refresh_startup()

    def build_benchmark(s, p):
        intro = tk.Frame(p, bg=PN, highlightthickness=1, highlightbackground="#203451"); intro.pack(fill="x", padx=8, pady=8)
        tk.Label(intro, text="BENCHMARK LOCAL DE CPU", bg=PN, fg=NEON, font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=15, pady=(12, 4))
        tk.Label(intro, text="Executa um teste curto de calculo. O resultado compara execucoes deste mesmo teste; nao representa FPS de jogos.",
                 bg=PN, fg="#9aacc5", font=("Segoe UI", 9), wraplength=850, justify="left").pack(anchor="w", padx=15, pady=(0, 12))
        row = tk.Frame(p, bg=BG); row.pack(fill="x", padx=8, pady=8)
        s.btn(row, "Executar teste de 4 segundos", s.run_benchmark).pack(side="left")
        s.bench_out = tk.Text(p, bg=PN, fg=TXT, relief="flat", font=("Cascadia Mono", 10), padx=14, pady=12, height=12)
        s.bench_out.pack(fill="both", expand=True, padx=8, pady=8)
        tk.Label(p, text="REGISTRAR RESULTADO DE UMA PARTIDA", bg=BG, fg=NEON, font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=10, pady=(8, 2))
        form = tk.Frame(p, bg=PN); form.pack(fill="x", padx=8, pady=5)
        s.bgame = ttk.Combobox(form, values=sorted(NOME2KEY), width=22, state="readonly"); s.bgame.set("Valorant"); s.bgame.pack(side="left", padx=6, pady=9)
        s.bfps = tk.Entry(form, width=8, bg="#0a1424", fg=TXT, insertbackground=TXT, relief="flat"); s.bfps.insert(0, "FPS medio"); s.bfps.pack(side="left", padx=6, ipady=7)
        s.blow = tk.Entry(form, width=8, bg="#0a1424", fg=TXT, insertbackground=TXT, relief="flat"); s.blow.insert(0, "1% low (opcional)"); s.blow.pack(side="left", padx=6, ipady=7)
        s.btn(form, "Salvar resultado", s.save_game_benchmark, GRN).pack(side="left", padx=6)
        s.bench_tree = ttk.Treeview(p, columns=("date", "game", "avg", "low"), show="headings", height=5)
        for col, title, width in [("date", "DATA", 145), ("game", "JOGO", 210), ("avg", "FPS MEDIO", 100), ("low", "1% LOW", 100)]:
            s.bench_tree.heading(col, text=title); s.bench_tree.column(col, width=width)
        s.bench_tree.pack(fill="x", padx=8, pady=6)
        s.load_game_benchmarks()

    def build_optimizer(s, p):
        s.nota(p, "O BoostRAM analisa configuracoes e apresenta sugestoes. Nenhuma alteracao sensivel sera aplicada sem confirmacao.")
        row = tk.Frame(p, bg=BG); row.pack(fill="x", padx=8, pady=8)
        s.btn(row, "Analisar meu PC", s.refresh_recommendations).pack(side="left")
        s.rec_out = tk.Text(p, bg=PN, fg=TXT, relief="flat", font=("Cascadia Mono", 10), padx=14, pady=12)
        s.rec_out.pack(fill="both", expand=True, padx=8, pady=8)
        s.refresh_recommendations()

    # --- NETWORK CENTER: diagnostico real de conectividade, sem prometer tunel/rota magica ---
    def build_network(s, p):
        intro = tk.Frame(p, bg=PN, highlightthickness=1, highlightbackground="#203451")
        intro.pack(fill="x", padx=8, pady=(8, 10))
        tk.Label(intro, text="BOOSTRAM NETWORK  /  CONNECTION LAB", bg=PN, fg=NEON,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(12, 3))
        tk.Label(intro, text="Meça latencia, jitter, perda de pacotes, DNS e caminhos de rede. Os testes diagnosticam a conexao; nao alteram rotas do jogo nem criam VPN.",
                 bg=PN, fg="#9aacc5", font=("Segoe UI", 9), wraplength=850, justify="left").pack(anchor="w", padx=14, pady=(0, 12))
        live = tk.Frame(p, bg=BG); live.pack(fill="x", padx=8, pady=(0, 9))
        s.net_down = tk.Label(live, text="DOWNLOAD  --", bg=PN, fg=NEON, font=("Segoe UI", 11, "bold"), padx=15, pady=12)
        s.net_down.pack(side="left", fill="x", expand=True, padx=(0, 5))
        s.net_up = tk.Label(live, text="UPLOAD  --", bg=PN, fg=GRN, font=("Segoe UI", 11, "bold"), padx=15, pady=12)
        s.net_up.pack(side="left", fill="x", expand=True, padx=(5, 0))
        controls = tk.Frame(p, bg=BG); controls.pack(fill="x", padx=8, pady=5)
        tk.Label(controls, text="HOST / IP PARA TESTAR:", bg=BG, fg="#9aacc5", font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 8))
        s.net_host = tk.Entry(controls, width=27, bg="#0a1424", fg=TXT, insertbackground=TXT, relief="flat", font=("Segoe UI", 10))
        s.net_host.insert(0, "1.1.1.1"); s.net_host.pack(side="left", ipady=8, padx=(0, 8))
        s.btn(controls, "Testar ping", lambda: s.network_ping()).pack(side="left", padx=3)
        s.btn(controls, "Rastrear rota", lambda: s.network_trace(), YEL).pack(side="left", padx=3)
        s.btn(controls, "Testar DNS", lambda: s.network_dns(), GRN).pack(side="left", padx=3)
        actions = tk.Frame(p, bg=BG); actions.pack(fill="x", padx=8, pady=(2, 8))
        s.btn(actions, "Atualizar adaptadores", s.network_adapters).pack(side="left", padx=(0, 6))
        s.btn(actions, "Testar estabilidade (10 pings)", lambda: s.network_ping(count=10), GRN).pack(side="left", padx=6)
        s.net_adapters = tk.Label(p, text="Adaptadores de rede: aguardando consulta...", bg=PN, fg=TXT,
                                  justify="left", anchor="w", font=("Cascadia Mono", 9), padx=12, pady=10)
        s.net_adapters.pack(fill="x", padx=8, pady=(0, 8))
        box = tk.Frame(p, bg=PN, highlightthickness=1, highlightbackground="#203451"); box.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        tk.Label(box, text="RELATORIO DE REDE", bg=PN, fg=NEON, font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        s.net_out = tk.Text(box, bg="#0a1424", fg=TXT, relief="flat", font=("Cascadia Mono", 9), padx=12, pady=10, wrap="word")
        s.net_out.pack(fill="both", expand=True, padx=9, pady=(0, 9))
        s.net_out.insert("end", "Pronto para testar. Comece pelo ping e compare mais de um destino.\n\nDica: ping ate 1.1.1.1 ou 8.8.8.8 mede conectividade geral, nao necessariamente o servidor da sua partida.")
        s.network_adapters()

    def network_write(s, text):
        def paint():
            s.net_out.insert("end", "\n\n" + text + "\n" + "─" * 58 + "\n")
            s.net_out.see("end")
        s.ui(paint)

    def network_host_value(s):
        host = s.net_host.get().strip()
        if not host or not re.fullmatch(r"[A-Za-z0-9.-]{1,253}", host) or host.startswith("-"):
            messagebox.showwarning("BoostRAM Network", "Informe um dominio ou endereco IP valido.")
            return None
        return host

    def network_ping(s, count=10):
        host = s.network_host_value()
        if not host: return
        def work():
            try:
                started = time.strftime("%d/%m/%Y %H:%M:%S")
                r = subprocess.run(["ping", "-n", str(count), "-w", "1200", host], capture_output=True, text=True, timeout=count * 2 + 8, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                raw = (r.stdout or "") + "\n" + (r.stderr or "")
                times = [float(x.replace(",", ".")) for x in re.findall(r"(?:time|tempo)[=<]\s*([0-9]+(?:[.,][0-9]+)?)\s*ms", raw, re.I)]
                lost = max(0, count - len(times)); loss = lost / count * 100
                if times:
                    avg, mn, mx = statistics.mean(times), min(times), max(times)
                    jitter = statistics.mean([abs(times[i]-times[i-1]) for i in range(1, len(times))]) if len(times) > 1 else 0.0
                    rating = "ESTAVEL" if loss == 0 and jitter < 8 else ("OSCILANDO" if loss < 20 else "INSTAVEL")
                    summary = (f"PING PARA {host}\nHorario: {started}\nRespostas: {len(times)}/{count}\nPerda estimada: {loss:.1f}%\n"
                               f"Media: {avg:.1f} ms | Min: {mn:.1f} ms | Max: {mx:.1f} ms\nJitter aproximado (media da variacao entre respostas): {jitter:.1f} ms\nStatus: {rating}\n\n")
                else:
                    summary = f"PING PARA {host}\nNenhuma resposta reconhecida ({count} tentativas). Pode haver bloqueio de ICMP, host indisponivel ou problema de rede.\n\n"
                summary += "Saida do Windows:\n" + raw[-3500:]
                s.network_write(summary); s.log(f"[rede] Ping para {host}: {len(times)}/{count} respostas")
                try:
                    path = APP / "historico_rede.csv"; fresh = not path.exists()
                    with open(path, "a", newline="", encoding="utf-8") as f:
                        w = csv.writer(f)
                        if fresh: w.writerow(["data", "host", "respostas", "tentativas", "perda_pct", "media_ms", "jitter_ms"])
                        w.writerow([started, host, len(times), count, f"{loss:.1f}", f"{statistics.mean(times):.1f}" if times else "", f"{jitter:.1f}" if times else ""])
                except Exception: pass
            except Exception as e: s.network_write(f"Falha no teste de ping para {host}: {e}")
        s.network_write(f"Executando {count} tentativas para {host}..."); s.bg(work)

    def network_trace(s):
        host = s.network_host_value()
        if not host: return
        def work():
            try:
                s.network_write(f"RASTREAMENTO DE ROTA PARA {host}\nO tracert mostra os saltos visiveis entre seu PC e o destino. Asteriscos podem indicar roteadores que nao respondem a esse tipo de teste, nao necessariamente falha.")
                r = subprocess.run(["tracert", "-d", "-h", "16", "-w", "700", host], capture_output=True, text=True, timeout=35, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                s.network_write((r.stdout or r.stderr or "Sem resultado do tracert.")[-6500:])
                s.log(f"[rede] Rastreamento de rota concluido: {host}")
            except Exception as e: s.network_write(f"Falha no tracert: {e}")
        s.bg(work)

    def network_dns(s):
        host = s.network_host_value()
        if not host: return
        def work():
            try:
                t0 = time.perf_counter(); ips = sorted(set(x[4][0] for x in socket.getaddrinfo(host, None, type=socket.SOCK_STREAM))); elapsed = (time.perf_counter()-t0)*1000
                try: dns = subprocess.run(["nslookup", host], capture_output=True, text=True, timeout=8, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)); detail = dns.stdout or dns.stderr
                except Exception as e: detail = str(e)
                s.network_write(f"CONSULTA DNS PARA {host}\nIPs encontrados: {', '.join(ips) if ips else 'nenhum'}\nTempo local de resolucao: {elapsed:.1f} ms\n\n{detail[-3000:]}")
                s.log(f"[rede] DNS consultado: {host}")
            except Exception as e: s.network_write(f"Falha ao resolver {host}: {e}")
        s.bg(work)

    def network_adapters(s):
        def work():
            lines = ["ADAPTADORES DE REDE / ENDERECOS"]
            try:
                stats = psutil.net_if_stats(); addrs = psutil.net_if_addrs()
                for name, st in stats.items():
                    ifaddrs = addrs.get(name, []); ips = [a.address for a in ifaddrs if a.family == socket.AF_INET]
                    macs = [a.address for a in ifaddrs if getattr(a.family, "name", "") == "AF_LINK"]
                    lines.append(f"{name}\n  Estado: {'ATIVO' if st.isup else 'inativo'} | Velocidade reportada: {st.speed or 'N/D'} Mbps | MTU: {st.mtu}\n  IPv4: {', '.join(ips) if ips else 'N/D'}")
            except Exception as e: lines.append(f"Nao foi possivel consultar adaptadores: {e}")
            s.ui(lambda: s.net_adapters.config(text="\n".join(lines)))
        s.bg(work)

    def network_live_tick(s):
        try:
            now = time.monotonic(); cur = psutil.net_io_counters(); dt = max(.1, now - s.net_last_time)
            down = max(0, cur.bytes_recv - s.net_last.bytes_recv) / dt / 1024**2
            up = max(0, cur.bytes_sent - s.net_last.bytes_sent) / dt / 1024**2
            s.net_down.config(text=f"DOWNLOAD  {down:.2f} MB/s")
            s.net_up.config(text=f"UPLOAD  {up:.2f} MB/s")
            s.net_last, s.net_last_time = cur, now
        except Exception: pass

    def refresh_hardware(s):
        def work():
            h = hardware()
            disks = ps("Get-PhysicalDisk | Select FriendlyName,MediaType,HealthStatus,Size | ConvertTo-Json -Compress")
            try:
                data = json.loads(disks) if disks else []
                if isinstance(data, dict): data = [data]
            except Exception: data = []
            def paint():
                s.hw = h
                s.hw_box.config(text=f"PROCESSADOR: {h['cpu']}\nNUCLEOS/THREADS: {h['nuc']}\n\nPLACA DE VIDEO: {h['gpu'] or 'Nao identificada'}\n\nMEMORIA RAM:\n{h['ram'] or 'Nao identificada'}\n\nPLACA-MAE: {h['placa'] or 'Nao identificada'}")
                s.disk_tree.delete(*s.disk_tree.get_children())
                for d in data:
                    try: size = f"{float(d.get('Size') or 0)/2**30:.1f} GB"
                    except Exception: size = "N/D"
                    s.disk_tree.insert("", "end", values=(d.get("FriendlyName", "Disco"), d.get("MediaType", "N/D"), d.get("HealthStatus", "N/D"), size))
            s.ui(paint)
        s.bg(work)

    def refresh_disk_health(s):
        s.refresh_hardware(); s.log("Consultando status reportado pelo Windows para os discos.")

    def refresh_startup(s):
        def work():
            raw = ps("Get-CimInstance Win32_StartupCommand | Select-Object Name,Command,Location | ConvertTo-Json -Compress")
            try:
                data = json.loads(raw) if raw else []
                if isinstance(data, dict): data = [data]
            except Exception: data = []
            def paint():
                s.start_tree.delete(*s.start_tree.get_children())
                for i, item in enumerate(data):
                    s.start_tree.insert("", "end", iid=str(i), values=(item.get("Name", ""), item.get("Command", ""), item.get("Location", "")))
            s.ui(paint)
        s.bg(work)

    def toggle_autostart(s):
        enabled = bool(s.auto_var.get())
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE)
            name = "BoostRAMPro"
            if enabled:
                exe = sys.executable
                flags = "--semadmin --bandeja" if pystray else "--semadmin"
                if getattr(sys, "frozen", False):
                    # Em um executavel PyInstaller, nao passe o proprio EXE como script.
                    command = f'"{exe}" {flags}'
                else:
                    if exe.lower().endswith("python.exe"):
                        candidate = exe[:-10] + "pythonw.exe"
                        if os.path.exists(candidate): exe = candidate
                    script = os.path.abspath(sys.argv[0])
                    command = f'"{exe}" "{script}" {flags}'
                winreg.SetValueEx(key, name, 0, winreg.REG_SZ, command)
            else:
                try: winreg.DeleteValue(key, name)
                except FileNotFoundError: pass
            winreg.CloseKey(key)
            s.cfg["autostart"] = enabled; salvar(s.cfg)
            s.log("Inicializacao automatica " + ("ativada" if enabled else "desativada") + ".")
        except Exception as e:
            s.auto_var.set(not enabled)
            messagebox.showerror("Inicializacao", f"Nao foi possivel alterar a inicializacao: {e}")

    def run_benchmark(s):
        def work():
            start = time.perf_counter(); deadline = start + 4.0; count = 0; n = 10000
            while time.perf_counter() < deadline:
                # Trabalho inteiro deterministico e limitado, sem alocar grandes blocos de memoria.
                for x in range(2, 250):
                    prime = True
                    for d in range(2, int(x ** 0.5) + 1):
                        if x % d == 0: prime = False; break
                    count += int(prime)
                n += 1
            elapsed = time.perf_counter() - start
            score = count / elapsed
            msg = ("TESTE CONCLUIDO\n\n" f"Duracao: {elapsed:.2f} s\nOperacoes contabilizadas: {count:,}\n" f"Indice deste teste: {score:,.0f} operacoes/s\n\n" "Use o mesmo teste para comparar o PC antes/depois. Temperatura, processos em segundo plano e energia podem alterar o resultado.\nEste indice nao e uma nota universal nem uma previsao de FPS.")
            s.ui(lambda: (s.bench_out.delete("1.0", "end"), s.bench_out.insert("end", msg)))
            s.log(f"Benchmark CPU concluido: {score:,.0f} operacoes/s")
        s.bench_out.delete("1.0", "end"); s.bench_out.insert("end", "Executando teste curto... mantenha o PC em repouso.")
        s.bg(work)

    def load_game_benchmarks(s):
        path = APP / "benchmarks_jogos.csv"
        s.bench_tree.delete(*s.bench_tree.get_children())
        try:
            with open(path, newline="", encoding="utf-8") as f:
                for row in list(csv.DictReader(f))[-30:]:
                    s.bench_tree.insert("", "end", values=(row.get("data", ""), row.get("jogo", ""), row.get("fps_medio", ""), row.get("um_pct_low", "")))
        except Exception: pass

    def save_game_benchmark(s):
        try:
            avg = float(s.bfps.get().replace(",", "."))
            low_text = s.blow.get().strip()
            low = float(low_text.replace(",", ".")) if low_text and "opcional" not in low_text.lower() else ""
            if avg <= 0 or avg > 2000 or (low != "" and (low < 0 or low > avg)):
                raise ValueError
            game = s.bgame.get()
            if game not in NOME2KEY: raise ValueError
        except Exception:
            messagebox.showinfo("Benchmark", "Informe um FPS medio valido e, se quiser, um 1% low menor ou igual ao FPS medio.")
            return
        path = APP / "benchmarks_jogos.csv"; fresh = not path.exists()
        with open(path, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if fresh: w.writerow(["data", "jogo", "fps_medio", "um_pct_low"])
            w.writerow([time.strftime("%d/%m/%Y %H:%M"), game, f"{avg:.1f}", f"{low:.1f}" if low != "" else ""])
        s.bfps.delete(0, "end"); s.bfps.insert(0, "FPS medio")
        s.blow.delete(0, "end"); s.blow.insert(0, "1% low (opcional)")
        s.load_game_benchmarks(); s.log(f"Resultado de benchmark salvo: {game} | {avg:.0f} FPS")

    def refresh_recommendations(s):
        vm = psutil.virtual_memory(); rec = []
        if vm.percent >= 85: rec.append("[ALTA] RAM muito ocupada agora. Confira os maiores processos antes de fechar qualquer aplicativo.")
        elif vm.total < 8 * 2**30: rec.append("[MEDIA] Menos de 8 GB de RAM detectados. Mais memoria pode ajudar em jogos e multitarefa, se a placa-mae suportar.")
        else: rec.append("[OK] Quantidade de RAM detectada: " + f"{vm.total/2**30:.1f} GB.")
        try:
            du = psutil.disk_usage("C:\\")
            if du.percent > 90: rec.append(f"[ALTA] Unidade C: esta com {du.percent:.0f}% de ocupacao. Libere espaco com ferramentas do Windows.")
            else: rec.append(f"[OK] Espaco usado em C: {du.percent:.0f}%.")
        except Exception: rec.append("[INFO] Nao foi possivel consultar o espaco da unidade C:.")
        rec.append("[INFO] Mantenha drivers de GPU atualizados pelo fabricante e evite utilitarios que prometem liberar RAM permanentemente.")
        rec.append("[INFO] Para diagnosticar travamentos, compare temperaturas, uso de CPU/GPU, eventos do Windows e estabilidade da fonte.")
        s.rec_out.delete("1.0", "end"); s.rec_out.insert("end", "\n\n".join(rec))

    def vig_agora(s): s.vigia.ult = 0; s.log("[vigia] verificacao manual"); s.bg(s.vigia.tick)
    def fill_extra(s):
        s.xv.delete(*s.xv.get_children())
        for e, k in s.cfg["jogos_extra"].items(): s.xv.insert("", "end", iid=e, values=(e, GAMES.get(k, {}).get("nome", k)))
    def add_extra(s):
        e = s.ex.get().strip().lower(); k = NOME2KEY.get(s.ext.get())
        if e.endswith(".exe") and k: s.cfg["jogos_extra"][e] = k; EXE[e] = k; salvar(s.cfg); s.fill_extra(); s.ex.delete(0, "end")
    def rem_extra(s):
        i = s.xv.focus()
        if i: s.cfg["jogos_extra"].pop(i, None); EXE.pop(i, None); salvar(s.cfg); s.fill_extra()
    def build_rdr(s, p):
        s.lbl(p, "Red Dead Redemption 2 - teste DX12 x Vulkan", NEON, ("Segoe UI", 11, "bold")).pack(anchor="w", padx=10, pady=(10, 2))
        s.l_api = s.lbl(p, "API grafica atual: ...", YEL); s.l_api.pack(anchor="w", padx=10)
        r = tk.Frame(p, bg=BG); r.pack(fill="x", padx=10, pady=6)
        s.btn(r, "Usar DX12", lambda: s.rdr_trocar("DX12")).pack(side="left"); s.btn(r, "Usar Vulkan", lambda: s.rdr_trocar("Vulkan")).pack(side="left", padx=6)
        s.btn(r, "Atualizar", s.rdr_refresh, GRN).pack(side="left")
        s.btn(r, "Preparar PC (limpar temp + RAM)", lambda: s.bg(s.rdr_preparar), YEL).pack(side="left", padx=6)
        s.nota(p, "Como testar: jogue uma sessao com cada API. O vigia anota sozinho se o RDR2 travou (erro registrado pelo Windows). No fim, informe o FPS medio aqui.")
        r = tk.Frame(p, bg=BG); r.pack(fill="x", padx=10, pady=6)
        s.lbl(r, "FPS medio da ultima sessao:").pack(side="left"); s.rf = tk.Entry(r, width=6, bg=PN, fg=TXT, insertbackground=TXT); s.rf.pack(side="left", padx=4)
        s.rc = tk.BooleanVar(); tk.Checkbutton(r, text="Travou", variable=s.rc, bg=BG, fg=TXT, selectcolor=PN, activebackground=BG, activeforeground=NEON).pack(side="left")
        s.btn(r, "Registrar", s.rdr_manual, GRN).pack(side="left", padx=6)
        s.rv = ttk.Treeview(p, columns=("d", "a", "m", "f", "c"), show="headings", height=7)
        for c, tx, w in [("d", "Data", 130), ("a", "API", 80), ("m", "Min", 60), ("f", "FPS", 60), ("c", "Travou", 70)]: s.rv.heading(c, text=tx); s.rv.column(c, width=w)
        s.rv.pack(fill="x", padx=10); s.l_res = s.lbl(p, "", GRN); s.l_res.pack(anchor="w", padx=10, pady=6)
        s.nota(p, "Se travar com 8 GB de RAM: feche apps pesados (o vigia faz isso ao detectar o jogo), mantenha o arquivo de paginacao no SSD e teste a outra API. O app guarda um backup do system.xml original.")
        s.rdr_refresh()
    def rdr_refresh(s):
        def f():
            api = rdr_api()
            def m():
                s.l_api.config(text=f"API grafica atual: {api or 'nao encontrada (abra o jogo uma vez)'}")
                s.rv.delete(*s.rv.get_children())
                for t in s.cfg["rdr_testes"][-40:]: s.rv.insert("", "end", values=(t["data"], t["api"] or "?", t["min"], t["fps"] or "-", "SIM" if t["crash"] else "nao"))
                s.l_res.config(text=s.rdr_resumo())
            s.ui(m)
        s.bg(f)
    def rdr_resumo(s):
        g = {}
        for t in s.cfg["rdr_testes"]:
            d = g.setdefault(t["api"] or "?", [0, 0, []]); d[0] += 1; d[1] += bool(t["crash"])
            if t["fps"]: d[2].append(t["fps"])
        if not g: return "Sem testes ainda. Jogue com uma API, depois troque e jogue de novo."
        ls = [f"{a}: {n} sessoes, {c} travadas" + (f", FPS medio {sum(f) / len(f):.0f}" if f else "") for a, (n, c, f) in g.items()]
        ok = {a: v for a, v in g.items() if a in ("DX12", "Vulkan") and v[0] >= 2}
        if len(ok) == 2: ls.append("=> Melhor ate agora: " + min(ok, key=lambda a: (ok[a][1] / ok[a][0], -(sum(ok[a][2]) / len(ok[a][2]) if ok[a][2] else 0))))
        else: ls.append("Jogue pelo menos 2 sessoes com cada API para eu recomendar.")
        return "\n".join(ls)
    def rdr_registrar(s, api, crash, mins):
        s.cfg["rdr_testes"].append({"data": time.strftime("%d/%m %H:%M"), "api": api, "min": f"{mins:.0f}", "fps": None, "crash": bool(crash)}); salvar(s.cfg)
    def rdr_manual(s):
        try: fps = float(s.rf.get().replace(",", ".")) if s.rf.get().strip() else None
        except Exception: messagebox.showinfo("Red Dead", "Digite o FPS como numero."); return
        T = s.cfg["rdr_testes"]
        if T and T[-1]["fps"] is None and fps: T[-1]["fps"] = fps; T[-1]["crash"] = T[-1]["crash"] or s.rc.get()
        else: T.append({"data": time.strftime("%d/%m %H:%M"), "api": rdr_api(), "min": "-", "fps": fps, "crash": s.rc.get()})
        salvar(s.cfg); s.rf.delete(0, "end"); s.rdr_refresh()
    def rdr_preparar(s): s.log(f"Temp: {limpar_temp():.0f} MB removidos"); s.log(f"RAM: {s.otimizar(True):.0f} MB liberados")
    def rdr_trocar(s, api):
        if any((p.info["name"] or "").lower() == "rdr2.exe" for p in psutil.process_iter(["name"])):
            messagebox.showwarning("Red Dead", "Feche o jogo antes de trocar a API."); return
        def f():
            try:
                x = rdr_xml(); t = x.read_bytes().decode("utf-8", "ignore")
                if not re.search(r"<API>\s*kSettingAPI_\w+\s*</API>", t): raise ValueError("campo <API> nao encontrado no system.xml (abra o jogo uma vez)")
                bk = Path(str(x) + ".bak_boostram")
                if not bk.exists(): shutil.copy2(x, bk)
                x.write_bytes(re.sub(r"(<API>\s*kSettingAPI_)\w+(\s*</API>)", r"\g<1>" + api + r"\g<2>", t).encode("utf-8"))
                s.log(f"Red Dead: API trocada para {api} (backup do original: system.xml.bak_boostram)")
            except Exception as e: s.log(f"Red Dead: nao foi possivel trocar a API: {e}")
            s.rdr_refresh()
        s.bg(f)
    def erro_cb(s, *a):
        e = "".join(traceback.format_exception(*a))
        try: (APP / "erro.txt").write_text(e, encoding="utf-8")
        except Exception: pass
        s.log("ERRO: " + e.strip().splitlines()[-1])
    def banner(s):
        cv = s.bn = tk.Canvas(s.root, height=76, bg="#080f1d", highlightthickness=0)
        cv.pack(fill="x", before=s.nb if getattr(s, "nb", None) else None)
        cv.create_rectangle(0, 72, 3000, 76, fill=NEON, outline="")
        cv.create_oval(1010, -100, 1260, 150, fill="#102642", outline="")
        cv.create_oval(1080, -90, 1230, 80, fill="#142f50", outline="")
        cv.create_text(28, 29, anchor="w", text="BOOSTRAM", fill="#f2f7ff", font=("Segoe UI", 22, "bold"))
        cv.create_text(178, 31, anchor="w", text="PRO  3.0", fill=NEON, font=("Segoe UI", 15, "bold"))
        cv.create_text(30, 55, anchor="w", text="ULTIMATE PC & GAMING CONTROL CENTER", fill="#7186a6", font=("Segoe UI", 8, "bold"))
        cv.create_text(1120, 38, anchor="e", text="SYSTEM  /  OPTIMIZE  /  PLAY", fill="#9aacc5", font=("Segoe UI", 8, "bold"))
        s.luzes, s.fl, s.fo, s.nf = [], [], [], 0
    def anima(s):
        return
    def setlim(s, sp):
        try: s.cfg["limite_ram"] = int(sp.get()); salvar(s.cfg)
        except Exception: pass
    def bg(s, fn): threading.Thread(target=fn, daemon=True).start()
    # --- otimizacao ---
    def otimizar(s, total=False, skip=()):
        alvo = {a.lower() for a, v in s.cfg["apps"].items() if v}; antes = psutil.virtual_memory().available
        for p in psutil.process_iter(["name"]):
            n = (p.info["name"] or "").lower()
            if p.pid in skip or n in PROTEG: continue
            if total or n in alvo: trim(p.pid)
        time.sleep(1); return max(0, (psutil.virtual_memory().available - antes) / 2**20)
    def prioridade(s, nivel):
        alvo = {a.lower() for a, v in s.cfg["apps"].items() if v}
        for p in psutil.process_iter(["name"]):
            if (p.info["name"] or "").lower() in alvo:
                try: p.nice(nivel)
                except Exception: pass
    def bt_otimizar(s): s.bg(lambda: s.log(f"Otimizado: {s.otimizar():.0f} MB liberados (apps dos Perfis)"))
    def bt_fechar(s):
        if not messagebox.askyesno("Fechar", "Fechar: " + ", ".join(DESNEC) + "?"): return
        n = 0
        for p in psutil.process_iter(["name"]):
            if (p.info["name"] or "").lower() in DESNEC:
                try: p.terminate(); n += 1
                except Exception: pass
        s.log(f"{n} processos desnecessarios fechados")
    # --- perfis ---
    def fill_perfis(s):
        s.tv.delete(*s.tv.get_children())
        for a, v in s.cfg["apps"].items(): s.tv.insert("", "end", iid=a, values=(a, "SIM" if v else "nao"))
    def alterna(s, e):
        i = s.tv.focus()
        if i: s.cfg["apps"][i] = not s.cfg["apps"][i]; salvar(s.cfg); s.fill_perfis()
    def add_perfil(s):
        n = s.ent.get().strip().lower()
        if n.endswith(".exe"): s.cfg["apps"][n] = True; salvar(s.cfg); s.fill_perfis(); s.ent.delete(0, "end")
    def rem_perfil(s):
        i = s.tv.focus()
        if i: s.cfg["apps"].pop(i, None); salvar(s.cfg); s.fill_perfis()
    # --- hardware / fps ---
    def ler_hw(s):
        s.hw = hardware()
        gt = s.cfg["gpu_tier"] or tier(s.hw["gpu"], GPU_T, 3); ct = s.cfg["cpu_tier"] or tier(s.hw["cpu"], CPU_T, 4)
        def f():
            for sp, v in ((s.sg, gt), (s.sc, ct)): sp.delete(0, "end"); sp.insert(0, v)
            s.hwl.config(text=f"CPU: {s.hw['cpu']} ({s.hw['nuc']})\nGPU: {s.hw['gpu']}\nRAM: {s.hw['ram'].replace(chr(10), ' + ')}\nPlaca-mae: {s.hw['placa']}")
        s.ui(f)
    def sugerir_auto(s): s.calcular(auto=True)
    def calcular(s, auto=False):
        sel=s.cb["Jogo"].get(); k=s.jogo if (sel=="(auto)" and s.jogo) else NOME2KEY.get(sel)
        if not k:
            if not auto: messagebox.showinfo("FPS Lab","Escolha um jogo ou abra-o para detecção automática.")
            return
        try: gt,ct=int(s.sg.get()),int(s.sc.get())
        except Exception: return
        s.cfg["gpu_tier"],s.cfg["cpu_tier"]=gt,ct; salvar(s.cfg)
        res,meta,ram=s.cb["Resolucao"].get(),int(s.cb["Meta FPS"].get()),psutil.virtual_memory().total/2**30
        cal=s.cfg["calib"].get(k,1.0); g=GAMES[k]
        vals=[]
        for pr in PRE:
            f=prever_raw(k,gt,ct,res,pr,ram)*cal
            vals.append(f"{pr}: aproximadamente {f:.0f} FPS (faixa ilustrativa {f*.85:.0f}–{f*1.15:.0f})")
        best=None
        for r2 in list(RES)[list(RES).index(res)::-1]:
            for pr in ["Ultra","Alto","Medio","Baixo"]:
                if prever_raw(k,gt,ct,r2,pr,ram)*cal>=meta: best=(r2,pr); break
            if best: break
        txt=[f"JOGO: {g['nome']}  •  {res}",f"Hardware informado pelo modelo: GPU nível {gt}/10 | CPU nível {ct}/10 | RAM {ram:.1f} GB", "", "PREVISÃO POR QUALIDADE"]+vals+[""]
        if best:
            f=prever_raw(k,gt,ct,best[0],best[1],ram)*cal
            txt += [f"Sugestão inicial para a meta de {meta} FPS: {best[0]} + {best[1]} (modelo: ~{f:.0f} FPS)."]
        else: txt += [f"O modelo não encontrou uma combinação que alcance {meta} FPS com os níveis selecionados."]
        txt += ["", "DICAS DO JOGO", g["dica"], "", "LIMITAÇÃO: isto é uma ESTIMATIVA, não FPS capturado. O resultado real depende de mapa, cena, drivers, temperatura, memória, versão do jogo e configurações."]
        s.pred_out.delete("1.0","end"); s.pred_out.insert("end","\n".join(txt)); s.ultimo=k

    def save_fps_measure(s):
        try:
            avg=float(s.fr_avg.get().replace(",",".")); low=s.fr_low.get().strip()
            low=float(low.replace(",",".")) if low and low.lower()!="1% low" else None
            if avg<=0 or (low is not None and (low<=0 or low>avg)): raise ValueError()
        except Exception:
            messagebox.showinfo("FPS Lab","Informe um FPS médio válido. O 1% low é opcional e deve ser menor ou igual à média."); return
        game=s.fr_game.get(); note=s.fr_note.get().strip()
        line=f"{time.strftime('%d/%m/%Y %H:%M')} | {game} | Média: {avg:.0f} FPS | 1% low: {low:.0f} FPS" if low else f"{time.strftime('%d/%m/%Y %H:%M')} | {game} | Média: {avg:.0f} FPS | 1% low: não informado"
        if note and note!="Observação (opcional)": line += " | "+note
        s.fps_history.insert("end",line+"\n"); s.fps_history.see("end")
        try:
            fp=APP/"fps_medicoes.csv"; new=not fp.exists()
            with fp.open("a",newline="",encoding="utf-8-sig") as f:
                w=csv.writer(f); w.writerow(["data","jogo","fps_medio","1_percent_low","observacao"] if new else []) if False else None
                if new: w.writerow(["data","jogo","fps_medio","1_percent_low","observacao"])
                w.writerow([time.strftime('%Y-%m-%d %H:%M:%S'),game,avg,low or "",note])
        except Exception as e: s.log(f"Falha ao salvar medição FPS: {e}")
        s.fr_avg.delete(0,"end"); s.fr_avg.insert(0,"FPS médio"); s.fr_low.delete(0,"end"); s.fr_low.insert(0,"1% low")
        s.log(f"Medição registrada: {game} | {avg:.0f} FPS")

    def ensinar(s):
        messagebox.showinfo("FPS Lab","A calibração antiga foi removida desta tela para não misturar estimativa com medição real. Registre o resultado da partida na seção 'Resultado real'.")

    # --- diagnostico / disco / sessoes ---
    def bt_diag(s):
        s.dv.delete(*s.dv.get_children())
        def f():
            r = diagnostico()
            def m():
                for i, (n, p, so, a) in enumerate(r): s.dv.insert("", "end", iid=str(i), values=(n, p, so)); s.acoes[str(i)] = a
            s.ui(m)
        s.bg(f)
    def resolver(s):
        a = s.acoes.get(s.dv.focus())
        if not a: messagebox.showinfo("Resolver", "Sem correcao automatica para este item."); return
        def f():
            if a == "otimizar": s.log(f"Resolvido: {s.otimizar(True):.0f} MB liberados")
            elif a == "temp": s.log(f"Resolvido: {limpar_temp():.0f} MB removidos")
            elif a == "plano": set_plano(HP); s.log("Plano Alto desempenho ativado")
            elif a == "gamemode": sh(r'reg add "HKCU\Software\Microsoft\GameBar" /v AutoGameModeEnabled /t REG_DWORD /d 1 /f'); s.log("Modo Jogo ativado")
            elif a == "mdsched": subprocess.Popen("mdsched.exe"); s.log("Abrindo teste de memoria do Windows")
            elif a == "startup": os.startfile("ms-settings:startupapps")
        s.bg(f)
    def bt_disco(s):
        s.dk.delete(*s.dk.get_children()); s.log("Escaneando disco (pode levar 1-2 min)...")
        def f():
            u = Path.home(); pastas = [str(x) for x in u.iterdir() if x.is_dir()] + [str(u / "AppData" / "Local"), str(u / "AppData" / "Roaming"),
                 r"C:\Windows\Temp", r"C:\Windows\SoftwareDistribution", r"C:\ProgramData", r"C:\Program Files", r"C:\Program Files (x86)"]
            res = [(p, pasta_tam(p)) for p in pastas if os.path.isdir(p)]
            for a in ("pagefile.sys", "hiberfil.sys", "swapfile.sys"):
                try: res.append((f"C:\\{a}", os.path.getsize(f"C:\\{a}")))
                except Exception: pass
            res.sort(key=lambda x: -x[1])
            s.ui(lambda: [s.dk.insert("", "end", values=(p, f"{t/2**30:.2f} GB")) for p, t in res[:25]]); s.log("Escaneamento concluido")
        s.bg(f)
    def ler_sessoes(s):
        s.ss.delete("1.0", "end")
        try: s.ss.insert("end", "\n".join(SESS.read_text(encoding="utf-8").splitlines()[-30:]))
        except Exception: s.ss.insert("end", "Nenhuma sessao de jogo registrada ainda.")
    # --- ciclo / bandeja ---
    def tick(s):
        vm = psutil.virtual_memory(); s.network_live_tick() if hasattr(s, "net_down") else None; s.hr.append(vm.percent); s.hc.append(psutil.cpu_percent(None))
        s.hr, s.hc = s.hr[-90:], s.hc[-90:]
        s.l_ram.config(text=f"{vm.percent:.0f}%  |  {vm.used/2**30:.1f} / {vm.total/2**30:.1f} GB   •   CPU {s.hc[-1]:.0f}%")
        if hasattr(s, "l_gpu"):
            gpu = "N/D"
            try:
                raw = sh(["nvidia-smi", "--query-gpu=utilization.gpu,temperature.gpu,memory.used", "--format=csv,noheader,nounits"], 3)
                vals = [x.strip() for x in raw.split(",")]
                if len(vals) >= 3: gpu = f"{vals[0]}%  •  {vals[1]}°C"
            except Exception: pass
            s.l_gpu.config(text=gpu)
        s.side_status.config(text="● VIGIA ATIVO" if s.cfg["vigia"] else "○ VIGIA PAUSADO", fg=GRN if s.cfg["vigia"] else YEL)
        s.l_jogo.config(text=f"Vigia: JOGANDO {GAMES[s.jogo]['nome']} - modo jogo ativo" if s.jogo else ("Vigia: aguardando jogo..." if s.cfg["vigia"] else "Vigia desligado"))
        v = s.vigia
        s.l_vig.config(text=("● ATIVO" if s.cfg["vigia"] else "○ DESLIGADO") + (f"  |  jogando {GAMES[v.jogo]['nome']} ha {(time.time() - v.t0) / 60:.0f} min, {v.mb:.0f} MB liberados" if v.jogo else "  |  aguardando jogo") + f"\nUltimo evento: {getattr(s, 'ult_vigia', '-')}")
        s.cv.delete("all"); w = max(s.cv.winfo_width(), 400)
        for h, cor in ((s.hc, YEL), (s.hr, NEON)):
            pts = [c for i, v in enumerate(h) for c in (i * w / 89, 140 - v * 1.4)]
            if len(pts) >= 4: s.cv.create_line(*pts, fill=cor, width=2)
        s.cv.create_text(8, 8, anchor="nw", fill=NEON, text="RAM", font=("Segoe UI", 8, "bold")); s.cv.create_text(45, 8, anchor="nw", fill=YEL, text="CPU", font=("Segoe UI", 8, "bold"))
        s.root.after(1000, s.tick)
    def tray(s):
        if not pystray:
            s.root.iconify()
            return
        if s.icon is not None:
            s.root.withdraw()
            return
        # Emblema B estilizado para a bandeja; o ICO oficial continua no executavel.
        img = Image.new("RGBA", (64, 64), (7, 11, 26, 255))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((5, 5, 59, 59), radius=13, fill=(17, 22, 45, 255), outline=(0, 212, 255, 255), width=2)
        d.rounded_rectangle((17, 12, 25, 52), radius=3, fill=(167, 139, 250, 255))
        d.arc((19, 11, 49, 33), start=265, end=95, fill=(167, 139, 250, 255), width=8)
        d.arc((19, 29, 51, 53), start=265, end=95, fill=(0, 212, 255, 255), width=8)
        d.line((24, 12, 24, 52), fill=(225, 235, 255, 255), width=2)
        s.root.withdraw()
        m = pystray.Menu(
            pystray.MenuItem("Abrir BoostRAM Pro", lambda: s.ui(s.mostrar), default=True),
            pystray.MenuItem("Otimizar apps", lambda: s.ui(s.bt_otimizar)),
            pystray.MenuItem("Ativar/pausar Vigia", lambda: s.ui(s.toggle_vigia)),
            pystray.MenuItem("Encerrar completamente", lambda: s.ui(s.sair))
        )
        s.icon = pystray.Icon("BoostRAMPro", img, "BoostRAM Pro 3.0.1", m)
        threading.Thread(target=s.icon.run, daemon=True).start()
    def toggle_vigia(s):
        s.cfg["vigia"] = not bool(s.cfg.get("vigia", True))
        salvar(s.cfg)
        if hasattr(s, "vars") and "vigia" in s.vars:
            s.vars["vigia"].set(s.cfg["vigia"])
        s.log("Vigia " + ("ativado." if s.cfg["vigia"] else "pausado."))
    def mostrar(s):
        if s.icon: s.icon.stop(); s.icon = None
        s.root.deiconify(); s.root.lift()
    def sair(s):
        salvar(s.cfg)
        if s.icon: s.icon.stop()
        s.root.destroy(); os._exit(0)

def main():
    try:
        psutil.cpu_percent(None); App().root.mainloop()
    except Exception:
        e = traceback.format_exc()
        try: (APP / "erro.txt").write_text(e, encoding="utf-8")
        except Exception: pass
        ctypes.windll.user32.MessageBoxW(0, "O app falhou:\n\n" + e[-900:], "BoostRAM Pro", 0x10)

if __name__ == "__main__":
    main()