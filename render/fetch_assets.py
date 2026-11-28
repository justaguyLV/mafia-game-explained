"""Download CC0 PBR textures + HDRIs from Poly Haven (api.polyhaven.com). Falls back silently if a download fails."""
import json, os, sys, urllib.request
API = "https://api.polyhaven.com"
OUT = sys.argv[1] if len(sys.argv) > 1 else "assets"
os.makedirs(OUT, exist_ok=True)
H = {"User-Agent": "mafia-render-pipeline/1.0 (github.com/justaguyLV/mafia-game-explained)"}

def get(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=60))

def dl(url, path):
    with urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=180) as r, open(path, "wb") as f:
        f.write(r.read())
    print("  saved", path, os.path.getsize(path) // 1024, "KB")

def pick_url(files, key, fmts, res=("2k", "1k", "4k")):
    node = files.get(key) or {}
    for rs in res:
        for fm in fmts:
            u = (node.get(rs) or {}).get(fm, {})
            if isinstance(u, dict) and u.get("url"): return u["url"]
    return None

def hdri(out_name, candidates):
    for hid in candidates:
        try:
            u = pick_url(get(f"{API}/files/{hid}"), "hdri", ("hdr", "exr"))
            if u: dl(u, f"{OUT}/{out_name}"); print("HDRI", out_name, "<-", hid); return hid
        except Exception as e: print("  hdri fail", hid, e)

def texture(prefix, words, prefer=()):
    try:
        assets = get(f"{API}/assets?t=textures")
    except Exception as e:
        print("texture list fail", e); return
    def score(item):
        aid, info = item
        blob = (aid + " " + info.get("name", "") + " " + " ".join(info.get("tags", []) + info.get("categories", []))).lower()
        if not any(w in blob for w in words): return -1
        return 1 + sum(p in blob for p in prefer)
    ranked = sorted(((score(i), i[0]) for i in assets.items()), reverse=True)
    for sc, tid in ranked[:6]:
        if sc < 0: break
        try:
            files = get(f"{API}/files/{tid}")
            d = pick_url(files, "Diffuse", ("jpg", "png"))
            if not d: continue
            dl(d, f"{OUT}/{prefix}_diff.jpg")
            n = pick_url(files, "nor_gl", ("jpg", "png"))
            r = pick_url(files, "Rough", ("jpg", "png"))
            if n: dl(n, f"{OUT}/{prefix}_nor.jpg")
            if r: dl(r, f"{OUT}/{prefix}_rough.jpg")
            print("TEXTURE", prefix, "<-", tid); return tid
        except Exception as e: print("  texture fail", tid, e)

hdri("hdri_night.hdr", ["dikhololo_night", "moonlit_golf", "satara_night_no_lamps", "starmap_2020_4k"])
hdri("hdri_day.hdr", ["kloofendal_48d_partly_cloudy_puresky", "venice_sunset", "sunset_fairway", "kloppenheim_06_puresky"])
texture("leather", ["leather"], prefer=("red", "dark", "brown"))
texture("felt", ["fabric", "felt", "velvet", "carpet"], prefer=("green", "dark", "rough"))
print("files:", os.listdir(OUT))
