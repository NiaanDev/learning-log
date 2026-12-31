import json, os, subprocess, sys, urllib.request, datetime, pathlib

def update_readme(date, title):
    readme = pathlib.Path("README.md")
    if not readme.exists(): return
    text = readme.read_text()
    row = f"| [{date}](logs/{date}.md) | 🎬 {title} |"
    if row in text: return
    marker = "|---|---|\n"
    entries_at = text.find("## Entries")
    if entries_at >= 0 and marker in text[entries_at:]:
        cut = text.index(marker, entries_at) + len(marker)
        head, tail = text[:cut - len(marker)], text[cut:]
        # keep only the newest 14 rows
        rows = [l for l in tail.splitlines() if l.startswith("| [")]
        rest = "\n".join(l for l in tail.splitlines() if not l.startswith("| ["))
        rows = ([row] + rows)[:14]
        readme.write_text(head + marker + "\n".join(rows) + "\n" + rest.lstrip("\n"))

HANDLE = "@AkbarKurniaLearnsToSpeak"
STATE = pathlib.Path(".youtube-state.json")
seen = set(json.loads(STATE.read_text())) if STATE.exists() else set()
# list latest videos
out = subprocess.check_output(["yt-dlp","--flat-playlist","--playlist-end","5","--dump-json",f"https://www.youtube.com/{HANDLE}/videos"], text=True)
videos=[json.loads(l) for l in out.splitlines() if l.strip()]
new=[v for v in videos if v["id"] not in seen]
for v in reversed(new):
    vid=v["id"]; title=v.get("title","Untitled")
    subprocess.run(["yt-dlp","--skip-download","--write-auto-subs","--write-subs","--sub-langs","id.*,en.*","--sub-format","vtt","-o",f"/tmp/{vid}.%(ext)s",f"https://www.youtube.com/watch?v={vid}"],check=False)
    subs=""
    for p in sorted(pathlib.Path("/tmp").glob(f"{vid}*.vtt")):
        lines=[l.strip() for l in p.read_text(errors="ignore").splitlines() if l.strip() and "-->" not in l and not l.startswith(("WEBVTT","Kind:","Language:"))]
        subs=" ".join(dict.fromkeys(lines))[:12000]
        if subs: break
    if not subs:
        date=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).strftime("%Y-%m-%d")
        path=pathlib.Path(f"logs/{date}.md"); path.parent.mkdir(exist_ok=True)
        entry=f"\n## 🎬 {title}\n\n[Watch on YouTube](https://www.youtube.com/watch?v={vid})\n"
        if path.exists(): path.write_text(path.read_text()+entry)
        else: path.write_text(f"# {date}\n"+entry)
        update_readme(date,title); print("logged title only",vid); seen.add(vid); continue
    prompt=f"Ringkas video belajar ini jadi entri log belajar singkat dalam Bahasa Indonesia, sudut pandang orang pertama, maksimal 150 kata, jujur dan sederhana. Judul: {title}\n\nSubtitle:\n{subs}"
    body=json.dumps({"model":"qwen/qwen3.8-27b","messages":[{"role":"user","content":prompt}],"max_tokens":600}).encode()
    req=urllib.request.Request("https://api.groq.com/openai/v1/chat/completions",data=body,headers={"Authorization":f"Bearer {os.environ['GROQ_API_KEY']}","Content-Type":"application/json","User-Agent":"OpenAI/Python 1.0"})
    summary=json.load(urllib.request.urlopen(req))["choices"][0]["message"]["content"].strip()
    date=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).strftime("%Y-%m-%d")
    path=pathlib.Path(f"logs/{date}.md"); path.parent.mkdir(exist_ok=True)
    entry=f"\n## 🎬 {title}\n\n{summary}\n\n[Watch on YouTube](https://www.youtube.com/watch?v={vid})\n"
    if path.exists(): path.write_text(path.read_text()+entry)
    else: path.write_text(f"# {date}\n"+entry)
    update_readme(date,title); seen.add(vid); print("logged",vid)
STATE.write_text(json.dumps(sorted(seen)))
