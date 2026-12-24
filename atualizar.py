"""Gera o auto.js: wallpapers da Steam, clipes da pasta edits/ e imagens da pasta artes/."""
import json, os, re, time, urllib.parse, urllib.request
from datetime import datetime, timezone

PERFIL = "https://steamcommunity.com/id/bzt0/myworkshopfiles/?appid=431960&numperpage=30&p="
API = "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/"
CONHECIDA = "3226114742"  # obra sua, usada para identificar o autor

def baixar(url, dados=None):
    req = urllib.request.Request(url, data=dados, headers={"User-Agent": "Mozilla/5.0"})
    for tentativa in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            print("Falha:", e)
            time.sleep(20 * (tentativa + 1))
    return ""

def listar_ids():
    ids = []
    for p in range(1, 30):
        html = baixar(PERFIL + str(p))
        achados = re.findall(r'(?:filedetails/\?id=|data-publishedfileid="|"publishedfileid":")(\d+)', html)
        novos = [i for i in dict.fromkeys(achados) if i not in ids]
        if not novos:
            break
        ids += novos
        time.sleep(3)
    return ids

def detalhes(ids):
    saida = []
    for k in range(0, len(ids), 50):
        lote = ids[k:k + 50]
        form = {"itemcount": len(lote), **{f"publishedfileids[{n}]": i for n, i in enumerate(lote)}}
        texto = baixar(API, urllib.parse.urlencode(form).encode())
        if texto:
            saida += json.loads(texto)["response"]["publishedfiledetails"]
    return saida

def limpar(titulo):
    t = re.sub(r"\[.*?\]|\(.*?\)", "", titulo)
    t = re.sub(r"\b(4k|1080p)\b", "", t, flags=re.I)
    return re.sub(r"\s+", " ", t).strip(" -/|") or titulo

def pasta(nome, tipo, extensoes):
    if not os.path.isdir(nome):
        return []
    return [{"titulo": os.path.splitext(f)[0].replace("_", " "), "tipo": tipo,
             "arquivo": nome + "/" + urllib.parse.quote(f)}
            for f in sorted(os.listdir(nome)) if f.lower().endswith(extensoes)]

anterior = {"steam": {}, "data": ""}
if os.path.exists("auto.js"):
    anterior = json.loads(open("auto.js", encoding="utf-8").read().split("=", 1)[1].strip().rstrip(";"))

steam = dict(anterior["steam"])  # nunca apaga o que já existia se a Steam falhar
data = anterior["data"]
info = detalhes(list(dict.fromkeys([CONHECIDA] + listar_ids() + list(steam))))
autor = next((d.get("creator") for d in info if d["publishedfileid"] == CONHECIDA), None)
lidos = 0
for d in info:
    if d.get("result") != 1 or d.get("creator") != autor or d.get("consumer_app_id") != 431960 or d.get("banned"):
        continue
    steam[d["publishedfileid"]] = {"titulo": limpar(d["title"]), "arquivo": d.get("preview_url", ""),
                                   "inscritos": int(d.get("subscriptions", 0))}
    lidos += 1
if lidos:
    data = datetime.now(timezone.utc).strftime("%B %d, %Y")
print("Obras lidas na Steam:", lidos)

vistos = {a["arquivo"]: a.get("desde") for a in anterior.get("arquivos", [])}
arquivos = pasta("edits", "Edits", (".mp4", ".webm")) + pasta("artes", "Artwork", (".jpg", ".jpeg", ".png", ".gif", ".webp"))
for a in arquivos:
    a["desde"] = vistos.get(a["arquivo"]) or int(time.time())

saida = {"steam": steam, "data": data,
         "arquivos": arquivos}
open("auto.js", "w", encoding="utf-8").write("window.AUTO = " + json.dumps(saida, ensure_ascii=False, indent=1) + ";\n")
