#!/usr/bin/env python3
"""tops.py - recogida GRATUITA de datos públicos de redes sociales.

Sin APIs de pago ni claves. Fuentes:
  * yt-dlp (código abierto) para YouTube, TikTok y otras webs de vídeo.
  * API JSON pública de Reddit.
  * API pública de Bluesky (public.api.bsky.app).

Solo hace peticiones de lectura (GET). No escribe nada salvo el archivo que
indiques con --out. Salida: JSON normalizado por stdout.

Ejemplos:
  python3 tops.py youtube canal LaLiga --shorts -n 30 --out shorts.json
  python3 tops.py outliers shorts.json
  python3 tops.py youtube buscar "torneo futbol verano" -n 20 --recientes
  python3 tops.py youtube subs "https://www.youtube.com/watch?v=XXXX"
  python3 tops.py youtube comentarios "https://www.youtube.com/watch?v=XXXX" -n 200
  python3 tops.py tiktok perfil laliga -n 20
  python3 tops.py reddit buscar "futbol base" --sub futbol --t month
  python3 tops.py bluesky perfil bsky.app -n 50
  python3 tops.py video "https://..."   (cualquier web que soporte yt-dlp)
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

UA = "tops-research/1.0 (investigacion de contenido publico)"
TIMEOUT = 30


class TopsError(Exception):
    pass


# --------------------------------------------------------------------------
# utilidades
# --------------------------------------------------------------------------
def http_json(url: str, params: dict | None = None):
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise TopsError(f"HTTP {e.code} en {url.split('?')[0]}") from e
    except urllib.error.URLError as e:
        raise TopsError(f"Sin conexión con {url.split('?')[0]}: {e.reason}") from e


def ytdlp_cmd() -> list[str]:
    exe = shutil.which("yt-dlp")
    if exe:
        return [exe]
    try:
        import yt_dlp  # noqa: F401
        return [sys.executable, "-m", "yt_dlp"]
    except ImportError:
        raise TopsError("Falta yt-dlp (gratuito). Instálalo con:  pip install -U yt-dlp")


def ytdlp_json(args: list[str]) -> dict:
    cmd = ytdlp_cmd() + ["-J", "--no-warnings", "--ignore-no-formats-error", *args]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if p.returncode != 0 or not p.stdout.strip():
        err = (p.stderr or "").strip().splitlines()
        raise TopsError("yt-dlp falló: " + (err[-1] if err else f"código {p.returncode}"))
    return json.loads(p.stdout)


def fecha(v) -> str | None:
    """Normaliza YYYYMMDD, timestamp o ISO a YYYY-MM-DD."""
    if v in (None, ""):
        return None
    if isinstance(v, (int, float)):
        return datetime.fromtimestamp(v, tz=timezone.utc).strftime("%Y-%m-%d")
    s = str(v)
    if re.fullmatch(r"\d{8}", s):
        return f"{s[:4]}-{s[4:6]}-{s[6:]}"
    return s[:10]


def item(plataforma, **kw) -> dict:
    base = {
        "plataforma": plataforma, "id": None, "url": None, "autor": None,
        "titulo": None, "fecha": None, "duracion_s": None, "formato": None,
        "vistas": None, "likes": None, "comentarios": None, "compartidos": None,
    }
    base.update({k: v for k, v in kw.items() if k in base or v is not None})
    return base


def from_ytdlp_entry(e: dict, plataforma: str, formato: str | None = None) -> dict:
    url = e.get("webpage_url") or e.get("url")
    if plataforma == "youtube" and url and not url.startswith("http"):
        url = f"https://www.youtube.com/watch?v={e.get('id')}"
    dur = e.get("duration")
    fmt = formato or ("short" if "/shorts/" in (url or "") or (dur and dur <= 60) else "video")
    return item(
        plataforma, id=e.get("id"), url=url,
        autor=e.get("uploader") or e.get("channel") or e.get("creator") or e.get("playlist_uploader"),
        titulo=(e.get("title") or e.get("description") or "")[:300] or None,
        fecha=fecha(e.get("upload_date") or e.get("timestamp") or e.get("release_timestamp")),
        duracion_s=dur, formato=fmt,
        vistas=e.get("view_count"), likes=e.get("like_count"),
        comentarios=e.get("comment_count"), compartidos=e.get("repost_count"),
    )


def entries(info: dict) -> list[dict]:
    out = []
    for e in info.get("entries") or []:
        if e and e.get("_type") == "playlist" and e.get("entries"):
            out.extend(entries(e))
        elif e:
            out.append(e)
    return out


# --------------------------------------------------------------------------
# YouTube / TikTok / genérico (yt-dlp)
# --------------------------------------------------------------------------
def yt_canal(a):
    h = a.canal
    base = h if h.startswith("http") else f"https://www.youtube.com/@{h.lstrip('@')}"
    url = base.rstrip("/") + ("/shorts" if a.shorts else "/videos")
    flat = [] if a.completo else ["--flat-playlist"]
    info = ytdlp_json([*flat, "-I", f"1:{a.n}", url])
    return [from_ytdlp_entry(e, "youtube", "short" if a.shorts else None) for e in entries(info)][: a.n]


def yt_buscar(a):
    pref = "ytsearchdate" if a.recientes else "ytsearch"
    flat = [] if a.completo else ["--flat-playlist"]
    info = ytdlp_json([*flat, f"{pref}{a.n}:{a.consulta}"])
    return [from_ytdlp_entry(e, "youtube") for e in entries(info)]


def vtt_a_texto(vtt: str) -> str:
    lineas, prev = [], None
    for ln in vtt.splitlines():
        ln = ln.strip()
        if not ln or ln == "WEBVTT" or "-->" in ln or ln.isdigit() or ln.startswith(("Kind:", "Language:", "NOTE")):
            continue
        ln = re.sub(r"<[^>]+>", "", ln).strip()
        if ln and ln != prev:
            lineas.append(ln)
            prev = ln
    return " ".join(lineas)


def subs(a):
    with tempfile.TemporaryDirectory() as tmp:
        cmd = ytdlp_cmd() + [
            "--skip-download", "--no-warnings", "--write-subs", "--write-auto-subs",
            "--sub-langs", a.lang, "--sub-format", "vtt/best", "--convert-subs", "vtt",
            "-o", str(Path(tmp) / "%(id)s.%(ext)s"), a.url,
        ]
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        files = sorted(Path(tmp).glob("*.vtt"))
        if not files:
            raise TopsError("El vídeo no tiene subtítulos/transcripción pública "
                            f"en '{a.lang}'. {(p.stderr or '').strip()[-200:]}")
        f = files[0]
        texto = vtt_a_texto(f.read_text(encoding="utf-8", errors="replace"))
        return {"url": a.url, "idioma": f.suffixes[-2].lstrip(".") if len(f.suffixes) > 1 else None,
                "automatica": None, "texto": texto, "palabras": len(texto.split())}


def comentarios_video(a):
    plat = "tiktok" if "tiktok.com" in a.url else "youtube" if "youtu" in a.url else "video"
    extra = ["--extractor-args", f"youtube:max_comments={a.n},all,{a.n},0;comment_sort=top"] if plat == "youtube" else []
    info = ytdlp_json(["--skip-download", "--write-comments", *extra, a.url])
    coms = sorted(info.get("comments") or [], key=lambda c: c.get("like_count") or 0, reverse=True)[: a.n]
    return {
        "post": from_ytdlp_entry(info, plat),
        "comentarios": [{
            "texto": c.get("text"), "likes": c.get("like_count"),
            "es_respuesta": c.get("parent") not in (None, "root"),
            "fecha": fecha(c.get("timestamp")),
        } for c in coms],
    }


def tiktok_perfil(a):
    url = f"https://www.tiktok.com/@{a.usuario.lstrip('@')}"
    info = ytdlp_json(["-I", f"1:{a.n}", url])
    return [from_ytdlp_entry(e, "tiktok", "video") for e in entries(info)][: a.n]


def video(a):
    info = ytdlp_json(["--skip-download", a.url])
    host = urllib.parse.urlparse(a.url).hostname or "video"
    plat = next((p for p in ("youtube", "tiktok", "instagram", "facebook", "twitter", "x.com", "vimeo")
                 if p in host or (p == "youtube" and "youtu.be" in host)), host)
    return from_ytdlp_entry(info, plat)


# --------------------------------------------------------------------------
# Reddit (JSON público)
# --------------------------------------------------------------------------
def _reddit_post(d: dict) -> dict:
    return item(
        "reddit", id=d.get("id"), url="https://www.reddit.com" + d.get("permalink", ""),
        autor=d.get("author"), titulo=d.get("title"), fecha=fecha(d.get("created_utc")),
        formato="video" if d.get("is_video") else "texto" if d.get("is_self") else "enlace",
        likes=d.get("score"), comentarios=d.get("num_comments"),
        subreddit=d.get("subreddit"), texto=(d.get("selftext") or "")[:1000] or None,
    )


def reddit_buscar(a):
    if a.sub:
        url = f"https://www.reddit.com/r/{a.sub}/search.json"
        params = {"q": a.consulta, "restrict_sr": 1, "sort": a.orden, "t": a.t, "limit": a.n}
    else:
        url = "https://www.reddit.com/search.json"
        params = {"q": a.consulta, "sort": a.orden, "t": a.t, "limit": a.n}
    data = http_json(url, params)
    return [_reddit_post(c["data"]) for c in data.get("data", {}).get("children", [])]


def reddit_top(a):
    data = http_json(f"https://www.reddit.com/r/{a.sub}/top.json", {"t": a.t, "limit": a.n})
    return [_reddit_post(c["data"]) for c in data.get("data", {}).get("children", [])]


def reddit_comentarios(a):
    url = a.url.split("?")[0].rstrip("/") + ".json"
    data = http_json(url, {"limit": a.n, "sort": "top"})
    post = _reddit_post(data[0]["data"]["children"][0]["data"])
    out = []

    def walk(children, depth):
        for c in children:
            if c.get("kind") != "t1":
                continue
            d = c["data"]
            out.append({"texto": d.get("body"), "likes": d.get("score"),
                        "es_respuesta": depth > 0, "fecha": fecha(d.get("created_utc"))})
            rep = d.get("replies")
            if isinstance(rep, dict):
                walk(rep["data"]["children"], depth + 1)

    walk(data[1]["data"]["children"], 0)
    out.sort(key=lambda c: c["likes"] or 0, reverse=True)
    return {"post": post, "comentarios": out[: a.n]}


# --------------------------------------------------------------------------
# Bluesky (API pública)
# --------------------------------------------------------------------------
BSKY = "https://public.api.bsky.app/xrpc/"


def _bsky_post(p: dict) -> dict:
    h = p.get("author", {}).get("handle")
    rkey = p.get("uri", "").rsplit("/", 1)[-1]
    return item(
        "bluesky", id=rkey, url=f"https://bsky.app/profile/{h}/post/{rkey}", autor=h,
        titulo=(p.get("record", {}).get("text") or "")[:300] or None,
        fecha=fecha(p.get("record", {}).get("createdAt")), formato="texto",
        likes=p.get("likeCount"), comentarios=p.get("replyCount"),
        compartidos=(p.get("repostCount") or 0) + (p.get("quoteCount") or 0),
    )


def bsky_perfil(a):
    out, cursor = [], None
    while len(out) < a.n:
        params = {"actor": a.usuario.lstrip("@"), "limit": min(100, a.n - len(out)), "filter": "posts_no_replies"}
        if cursor:
            params["cursor"] = cursor
        data = http_json(BSKY + "app.bsky.feed.getAuthorFeed", params)
        feed = [f for f in data.get("feed", []) if "reason" not in f]  # sin reposts
        out.extend(_bsky_post(f["post"]) for f in feed)
        cursor = data.get("cursor")
        if not cursor or not data.get("feed"):
            break
        time.sleep(0.5)
    return out[: a.n]


def bsky_hilo(a):
    m = re.search(r"profile/([^/]+)/post/([^/?#]+)", a.url)
    if not m:
        raise TopsError("URL de Bluesky no válida (esperado bsky.app/profile/<usuario>/post/<id>)")
    actor, rkey = m.groups()
    if not actor.startswith("did:"):
        actor = http_json(BSKY + "com.atproto.identity.resolveHandle", {"handle": actor})["did"]
    data = http_json(BSKY + "app.bsky.feed.getPostThread",
                     {"uri": f"at://{actor}/app.bsky.feed.post/{rkey}", "depth": 6})
    th = data["thread"]
    out = []

    def walk(replies, depth):
        for r in replies or []:
            p = r.get("post")
            if not p:
                continue
            out.append({"texto": p.get("record", {}).get("text"), "likes": p.get("likeCount"),
                        "es_respuesta": depth > 0, "fecha": fecha(p.get("record", {}).get("createdAt"))})
            walk(r.get("replies"), depth + 1)

    walk(th.get("replies"), 0)
    out.sort(key=lambda c: c["likes"] or 0, reverse=True)
    return {"post": _bsky_post(th["post"]), "comentarios": out[: a.n]}


# --------------------------------------------------------------------------
# Análisis: outliers (publicaciones que superan la media propia de la cuenta)
# --------------------------------------------------------------------------
def interaccion(i: dict) -> float | None:
    vals = [i.get(k) for k in ("likes", "comentarios", "compartidos")]
    vals = [v for v in vals if isinstance(v, (int, float))]
    return float(sum(vals)) if vals else None


def etiqueta(lift: float | None) -> str:
    if lift is None:
        return "-"
    if lift >= 5:
        return "ENORME"
    if lift >= 2:
        return "FUERTE"
    if lift >= 1.5:
        return "LEVE"
    return ""


def outliers(a):
    raw = []
    for f in a.archivos:
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        d = d.get("datos", d) if isinstance(d, dict) else d
        raw.extend(d if isinstance(d, list) else [d])
    grupos: dict[tuple, list] = {}
    for i in raw:
        key = (i.get("plataforma"), i.get("autor") if not a.global_ else "*", i.get("formato") if a.por_formato else "*")
        grupos.setdefault(key, []).append(i)

    resultado = []
    for (plat, autor, fmt), items in grupos.items():
        metrica = a.metrica
        if metrica == "auto":
            con_vistas = sum(1 for i in items if isinstance(i.get("vistas"), (int, float)))
            metrica = "vistas" if con_vistas >= max(3, len(items) // 2) else "interaccion"
        valor = (lambda i: i.get("vistas")) if metrica == "vistas" else interaccion
        vals = [v for v in (valor(i) for i in items) if isinstance(v, (int, float))]
        mediana = statistics.median(vals) if vals else None
        for i in items:
            v = valor(i)
            lift = (v / mediana) if (mediana and isinstance(v, (int, float))) else None
            resultado.append({**i, "metrica": metrica, "valor": v, "mediana_cuenta": mediana,
                              "lift": round(lift, 2) if lift is not None else None,
                              "nivel": etiqueta(lift), "muestra": len(vals),
                              "confianza": "alta" if len(vals) >= 30 else "media" if len(vals) >= 10 else "BAJA"})
    resultado.sort(key=lambda r: r["lift"] or 0, reverse=True)
    return resultado


def tabla_md(rows: list[dict], top: int) -> str:
    out = ["| # | Publicación | Plataforma | Fecha | Métrica | Valor | Mediana | Lift | Nivel | Muestra (confianza) |",
           "|---:|---|---|---|---|---:|---:|---:|---|---|"]
    for n, r in enumerate(rows[:top], 1):
        t = (r.get("titulo") or r.get("id") or "").replace("|", "/").replace("\n", " ")[:70]
        out.append(f"| {n} | [{t}]({r.get('url')}) | {r.get('plataforma')} | {r.get('fecha') or '-'} | "
                   f"{r['metrica']} | {r['valor'] if r['valor'] is not None else '-'} | {r['mediana_cuenta'] or '-'} | "
                   f"{str(r['lift']) + 'x' if r['lift'] is not None else '-'} | {r['nivel']} | {r['muestra']} ({r['confianza']}) |")
    return "\n".join(out)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(prog="tops.py", description="Datos públicos de redes, gratis.")
    ap.add_argument("--out", help="guardar el JSON en este archivo (si no, se imprime)")
    sp = ap.add_subparsers(dest="fuente", required=True)

    yt = sp.add_parser("youtube").add_subparsers(dest="accion", required=True)
    p = yt.add_parser("canal"); p.add_argument("canal"); p.add_argument("-n", type=int, default=30)
    p.add_argument("--shorts", action="store_true"); p.add_argument("--completo", action="store_true",
                   help="metadatos completos (fecha, likes, comentarios); más lento"); p.set_defaults(fn=yt_canal)
    p = yt.add_parser("buscar"); p.add_argument("consulta"); p.add_argument("-n", type=int, default=20)
    p.add_argument("--recientes", action="store_true"); p.add_argument("--completo", action="store_true")
    p.set_defaults(fn=yt_buscar)
    p = yt.add_parser("subs"); p.add_argument("url"); p.add_argument("--lang", default="es.*,es,en.*,en")
    p.set_defaults(fn=subs)
    p = yt.add_parser("comentarios"); p.add_argument("url"); p.add_argument("-n", type=int, default=200)
    p.set_defaults(fn=comentarios_video)

    tt = sp.add_parser("tiktok").add_subparsers(dest="accion", required=True)
    p = tt.add_parser("perfil"); p.add_argument("usuario"); p.add_argument("-n", type=int, default=20)
    p.set_defaults(fn=tiktok_perfil)
    p = tt.add_parser("comentarios"); p.add_argument("url"); p.add_argument("-n", type=int, default=200)
    p.set_defaults(fn=comentarios_video)
    p = tt.add_parser("subs"); p.add_argument("url"); p.add_argument("--lang", default="es.*,es,en.*,en")
    p.set_defaults(fn=subs)

    rd = sp.add_parser("reddit").add_subparsers(dest="accion", required=True)
    p = rd.add_parser("buscar"); p.add_argument("consulta"); p.add_argument("--sub")
    p.add_argument("--orden", default="top", choices=["top", "relevance", "new", "comments", "hot"])
    p.add_argument("--t", default="month", choices=["hour", "day", "week", "month", "year", "all"])
    p.add_argument("-n", type=int, default=25); p.set_defaults(fn=reddit_buscar)
    p = rd.add_parser("top"); p.add_argument("sub")
    p.add_argument("--t", default="week", choices=["hour", "day", "week", "month", "year", "all"])
    p.add_argument("-n", type=int, default=25); p.set_defaults(fn=reddit_top)
    p = rd.add_parser("comentarios"); p.add_argument("url"); p.add_argument("-n", type=int, default=200)
    p.set_defaults(fn=reddit_comentarios)

    bs = sp.add_parser("bluesky").add_subparsers(dest="accion", required=True)
    p = bs.add_parser("perfil"); p.add_argument("usuario"); p.add_argument("-n", type=int, default=50)
    p.set_defaults(fn=bsky_perfil)
    p = bs.add_parser("hilo"); p.add_argument("url"); p.add_argument("-n", type=int, default=200)
    p.set_defaults(fn=bsky_hilo)

    p = sp.add_parser("video", help="metadatos de un vídeo de cualquier web soportada por yt-dlp")
    p.add_argument("url"); p.set_defaults(fn=video)

    p = sp.add_parser("outliers", help="detecta publicaciones por encima de la mediana de su cuenta")
    p.add_argument("archivos", nargs="+")
    p.add_argument("--metrica", default="auto", choices=["auto", "vistas", "interaccion"])
    p.add_argument("--por-formato", action="store_true", help="separar short/vídeo/texto")
    p.add_argument("--global", dest="global_", action="store_true", help="una sola mediana para todas las cuentas")
    p.add_argument("--top", type=int, default=15); p.add_argument("--md", action="store_true",
                   help="imprimir tabla Markdown en vez de JSON")
    p.set_defaults(fn=outliers)

    a = ap.parse_args(argv)
    try:
        datos = a.fn(a)
    except TopsError as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False), file=sys.stderr)
        return 1

    if getattr(a, "md", False):
        print(tabla_md(datos, a.top))
        return 0
    payload = {"fuente": a.fuente, "accion": getattr(a, "accion", None),
               "obtenido": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
               "total": len(datos) if isinstance(datos, list) else None, "datos": datos}
    txt = json.dumps(payload, ensure_ascii=False, indent=2)
    if a.out:
        Path(a.out).write_text(txt, encoding="utf-8")
        print(f"Guardado {a.out} ({payload['total'] or 1} elementos)", file=sys.stderr)
    else:
        print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
