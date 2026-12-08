#!/usr/bin/env python3
"""Build a page where the user assigns the focal species of every recording before upload.

Usage:
  python3 species_review.py REVIEW_DIR INDEX.csv OBSERVATIONS.csv [--version listen]

REVIEW_DIR: a folder made by `review.py build` (reports/, img/, audio/ are reused).
INDEX.csv: `by_checklist.py`'s index (file -> checklist); rows of --version are used.
OBSERVATIONS.csv: eBird observations export (subId, commonName, sciName, howMany, obsComments).

Writes REVIEW_DIR/species.html. Open it through `review.py serve REVIEW_DIR` (audio needs http),
at /species.html. Nothing is preselected: the name-based guess is shown as a hint only. The user
picks the focal species from the checklist's list (or types one that is missing), may add
background species, sound type and playback, and clicks "Export CSV", which downloads
species_review.csv (file, checklist, focal_species, not_on_checklist, additional_species, sounds,
playback, note). Upload only rows with a focal species.
"""
import csv
import glob
import json
import os
import sys

PAGE = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>Species review before upload</title>
<style>
:root{--bg:#fafaf7;--fg:#1d1d1b;--muted:#6b6b66;--line:#ddd;--acc:#2f6f4f;--warn:#a5462b}
@media (prefers-color-scheme:dark){:root{--bg:#1b1c1a;--fg:#ecebe6;--muted:#a3a29b;--line:#3a3b38;--acc:#7cc39c;--warn:#e38b6d}}
body{font:14px/1.45 -apple-system,system-ui,sans-serif;background:var(--bg);color:var(--fg);margin:0}
header{position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 18px;display:flex;gap:16px;align-items:center;z-index:2}
header h1{font-size:16px;margin:0;flex:1} .muted{color:var(--muted)} button{font:inherit;padding:5px 12px;border-radius:6px;border:1px solid var(--line);background:var(--bg);color:var(--fg);cursor:pointer}
button.primary{background:var(--acc);color:#fff;border-color:var(--acc)}
main{max-width:1200px;margin:0 auto;padding:8px 18px 80px}
h2{font-size:15px;margin:26px 0 6px;padding-top:8px;border-top:2px solid var(--line)} h2 a{color:inherit}
.spp{font-size:12.5px;color:var(--muted);margin-bottom:8px}
.card{border:1px solid var(--line);border-radius:8px;padding:10px 12px;margin:10px 0}
.card.done{border-color:var(--acc)} .card.todo{border-left:4px solid var(--warn)}
.top{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap} .fn{font-weight:600} .hint{font-size:12.5px;color:var(--muted)}
img{width:100%;height:auto;display:block;margin:6px 0;border-radius:4px} audio{width:100%}
.grid{display:grid;grid-template-columns:1.3fr 1fr 1fr;gap:10px;margin-top:6px} label{display:block;font-size:12px;color:var(--muted)}
select,input[type=text]{width:100%;font:inherit;padding:4px;border:1px solid var(--line);border-radius:5px;background:var(--bg);color:var(--fg);box-sizing:border-box}
.chk label{display:inline-block;margin-right:10px;color:var(--fg);font-size:13px}
</style></head><body>
<header><h1>Species review before upload <span class="muted" id="count"></span></h1>
<span class="muted">Choices are saved in this browser.</span>
<button class="primary" onclick="exportCsv()">Export CSV</button></header>
<main id="main"></main>
<script>
const DATA = /*__DATA__*/null;
const KEY = "species-review:" + DATA.title;
const saved = JSON.parse(localStorage.getItem(KEY) || "{}");
const SOUNDS = ["Song","Call","Flight call","Dawn song","Duet","Mechanical"];
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
function card(r, ck){
  const s = saved[r.file] || {};
  const opts = ck.species.map(x => `<option ${s.focal===x.name?"selected":""}>${esc(x.name)}</option>`).join("");
  const add = ck.species.map(x => `<option ${(s.add||[]).includes(x.name)?"selected":""}>${esc(x.name)}</option>`).join("");
  return `<div class="card" data-file="${esc(r.file)}">
   <div class="top"><span class="fn">${esc(r.file)}</span><span class="hint">${r.when} · ${r.minutes} min after checklist start${r.km!==""?` · ${r.km} km away`:""}${r.hint?` · name matches: ${esc(r.hint)}`:""}</span></div>
   ${r.img?`<img loading="lazy" src="${r.img}">`:""}${r.audio?`<audio controls preload="none" src="${r.audio}"></audio>`:""}
   <div class="grid">
    <div><label>Focal species (the bird the recording is for)</label>
      <select class="focal"><option value="">— choose —</option>${opts}<option value="__other" ${s.focal==="__other"?"selected":""}>Not on this checklist…</option><option value="__skip" ${s.focal==="__skip"?"selected":""}>Do not upload</option></select>
      <input type="text" class="other" placeholder="species missing from the checklist" value="${esc(s.other||"")}" style="margin-top:4px;${s.focal==="__other"?"":"display:none"}"></div>
    <div><label>Also audible (from the checklist; Cmd-click for several)</label><select class="add" multiple size="3">${add}</select></div>
    <div><label>Sounds</label><div class="chk">${SOUNDS.map(x=>`<label><input type="checkbox" value="${x}" ${(s.sounds||[]).includes(x)?"checked":""}> ${x}</label>`).join("")}</div>
      <label style="margin-top:4px">Playback</label><select class="pb"><option value="">not set</option><option ${s.pb==="Used"?"selected":""}>Used</option><option ${s.pb==="Not used"?"selected":""}>Not used</option></select></div>
   </div>
   <label style="margin-top:6px">Note for the upload (optional)</label><input type="text" class="note" value="${esc(s.note||"")}">
  </div>`;
}
function render(){
  const m = document.getElementById("main");
  m.innerHTML = DATA.checklists.map(ck => `<h2>${esc(ck.folder)} · <a href="https://ebird.org/checklist/${ck.id}" target="_blank">${ck.id}</a></h2>
   <div class="spp">On the checklist: ${ck.species.map(x=>esc(x.name)+(x.count?` (${esc(x.count)})`:"")).join(", ") || "none"}</div>
   ${ck.recs.map(r=>card(r,ck)).join("")}`).join("");
  m.querySelectorAll(".card").forEach(c => { c.addEventListener("input", () => save(c)); c.addEventListener("change", () => save(c)); mark(c); });
  count();
}
function read(c){
  return {focal: c.querySelector(".focal").value, other: c.querySelector(".other").value.trim(),
    add: [...c.querySelector(".add").selectedOptions].map(o=>o.value),
    sounds: [...c.querySelectorAll(".chk input:checked")].map(i=>i.value),
    pb: c.querySelector(".pb").value, note: c.querySelector(".note").value.trim()};
}
function save(c){ const s = read(c); saved[c.dataset.file] = s; localStorage.setItem(KEY, JSON.stringify(saved));
  c.querySelector(".other").style.display = s.focal==="__other" ? "" : "none"; mark(c); count(); }
function mark(c){ const s = saved[c.dataset.file]||{}; const ok = s.focal && (s.focal!=="__other" || s.other);
  c.classList.toggle("done", !!ok); c.classList.toggle("todo", !ok); }
function count(){ const n = DATA.checklists.reduce((a,c)=>a+c.recs.length,0);
  const d = document.querySelectorAll(".card.done").length; document.getElementById("count").textContent = `· ${d} of ${n} decided`; }
function exportCsv(){
  const q = v => `"${String(v).replace(/"/g,'""')}"`;
  const rows = [["file","checklist","focal_species","not_on_checklist","do_not_upload","additional_species","sounds","playback","note"]];
  for (const ck of DATA.checklists) for (const r of ck.recs){ const s = saved[r.file]||{};
    rows.push([r.file, ck.id, (s.focal&&!s.focal.startsWith("__"))?s.focal:(s.focal==="__other"?s.other:""), s.focal==="__other"?"yes":"",
      s.focal==="__skip"?"yes":"", (s.add||[]).join("; "), (s.sounds||[]).join("; "), s.pb||"", s.note||""]); }
  const blob = new Blob([rows.map(r=>r.map(q).join(",")).join("\n")], {type:"text/csv"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "species_review.csv"; a.click();
}
render();
</script></body></html>
"""


def main(argv):
    version = "listen"
    if "--version" in argv:
        i = argv.index("--version")
        version = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    out, idx_csv, obs_csv = argv
    ids = {}
    for f in glob.glob(os.path.join(out, "reports", "*_listen.json")):
        ids[json.load(open(f))["file"]] = os.path.basename(f).split("_")[0]
    obs = {}
    for o in csv.DictReader(open(obs_csv, encoding="utf-8-sig")):
        obs.setdefault(o["subId"], []).append(dict(name=o["commonName"], sci=o["sciName"], count=o.get("howMany", "")))
    cks = {}
    for r in csv.DictReader(open(idx_csv, encoding="utf-8")):
        if r.get("version", version) != version:
            continue
        key = r["checklist"] or "_none"
        ck = cks.setdefault(key, dict(id=r["checklist"], folder=os.path.dirname(r["folder"]) or r["folder"],
                                      start=r["checklist_start"], species=obs.get(r["checklist"], []), recs=[]))
        rid = ids.get(r["file"])
        ck["recs"].append(dict(file=r["file"], when=r["recorded"], minutes=r["minutes_after_start"], km=r["km_from_checklist"],
                               hint=r["species_on_checklist"], img=f"img/{rid}_listen.jpg" if rid else "",
                               audio=f"audio/{rid}_listen.wav" if rid else ""))
    data = dict(title=os.path.abspath(out), checklists=sorted(cks.values(), key=lambda c: (c["start"] or "9", c["folder"])))
    html = PAGE.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False))
    with open(os.path.join(out, "species.html"), "w", encoding="utf-8") as fh:
        fh.write(html)
    n = sum(len(c["recs"]) for c in data["checklists"])
    print(f"{n} recordings, {len(data['checklists'])} checklists -> {os.path.join(out, 'species.html')}")


if __name__ == "__main__":
    main(sys.argv[1:])
