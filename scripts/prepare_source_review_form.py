"""Prepare a private, local-only human review form from cached source evidence.

No network calls, human auto-labels or protected-file edits. Account links remain
in private local HTML. The reviewer chooses outcomes and downloads the CSV.
"""

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import html
import json
import os
from pathlib import Path
import re

from bs4 import BeautifulSoup
from steam_crawler import ROOT, atomic_text, read_jsonl


def utc(value):
    return datetime.fromtimestamp(int(value), timezone.utc).isoformat()


def prepare(dataset, evidence):
    dataset, evidence = Path(dataset), Path(evidence)
    private = (Path(os.environ["LOCALAPPDATA"]) / "WebMining/private_sampling").resolve()
    if private.is_relative_to(ROOT.resolve()):
        raise ValueError("Private form must remain outside the repository")
    report = json.loads((evidence / "source_verification.json").read_text(encoding="utf-8"))
    cached = (private / report["private_comparison_filename"]).resolve()
    if not cached.is_relative_to(private):
        raise ValueError("Invalid private evidence path")
    soup = BeautifulSoup(cached.read_text(encoding="utf-8"), "html.parser")
    views = {}
    for article in soup.select("article"):
        heading = article.select_one("h2")
        match = re.search(r"Review\s+(\d+)", heading.get_text() if heading else "")
        if match:
            views[match.group(1)] = article
    with (dataset / "source_spotcheck_template.csv").open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fields, rows = reader.fieldnames, list(reader)
    records = {r["review_id"]: r for r in read_jsonl(dataset / "cohort_reviews.jsonl")}
    results = {r["review_id"]: r for r in report["results"]}
    labels = [("human_game_check", "Game", ["pass", "fail", "uncertain"]),
              ("human_vote_check", "Vote", ["pass", "fail", "uncertain"]),
              ("human_date_check", "Dates", ["pass", "fail", "uncertain"]),
              ("human_text_check", "Text", ["pass", "fail", "uncertain"]),
              ("human_language", "Language", ["english", "non_english", "uncertain"]),
              ("human_meaningful_text", "Meaningful text", ["yes", "no", "uncertain"]),
              ("human_evidence_fidelity", "Evidence fidelity", ["pass", "fail", "uncertain"]),
              ("human_overall_outcome", "Overall source check", ["pass", "fail", "uncertain"])]
    cards = []
    for index, row in enumerate(rows, 1):
        rid = row["review_id"]
        record, result, view = records[rid], results[rid], views[rid]
        pre = view.select("pre")
        source_link = view.select_one("a[href]")["href"]
        observed_text = pre[-1].get_text() if pre else "Unavailable"
        observed_date = utc(result["observed_creation_day_utc"]) if "observed_creation_day_utc" in result else "Unavailable"
        observed_update = utc(result["observed_update_day_utc"]) if "observed_update_day_utc" in result else "Unavailable"
        controls = []
        for field, label, choices in labels:
            options = '<option value="">Choose after review</option>' + "".join(f'<option value="{choice}">{choice}</option>' for choice in choices)
            controls.append(f'<label>{label}<select data-rid="{rid}" data-field="{field}">{options}</select></label>')
        controls.append(f'<label>Notes / reason<textarea data-rid="{rid}" data-field="notes"></textarea></label>')
        cards.append(f'''<article><h2>{index}. {html.escape(record['item_title'])} — review {rid}</h2>
<a href="{html.escape(source_link, quote=True)}" target="_blank" rel="noreferrer">Open public source</a>
<p>Stored vote: {record['source_feedback']}; precision: {record['timestamp_precision']}.
Stored creation: {utc(record['timestamp'])}; stored update: {utc(record['timestamp_updated'])}.</p>
<p>Observed UI day (UTC proxy): {observed_date}; update day: {observed_update}.
Day-level source dates have uncertainty; API-seed seconds and public text dates can have different bounds.</p>
<p>Machine result: {html.escape(result['machine_outcome'])}; {html.escape(json.dumps(result.get('checks', {})))}</p>
<div class="columns"><section><h3>Stored text</h3><pre>{html.escape(record['text'])}</pre></section>
<section><h3>Observed source text</h3><pre>{html.escape(observed_text)}</pre></section></div>
<div class="controls">{''.join(controls)}</div></article>''')
    payload = json.dumps({"fields": fields, "rows": rows}, ensure_ascii=False).replace("<", "\\u003c")
    key = hashlib.sha256((dataset / "snapshot_manifest.json").read_bytes()).hexdigest()
    javascript = r'''
const payload=PAYLOAD; const fields=payload.fields, rows=payload.rows;
const inputs=Array.from(document.querySelectorAll('[data-field]'));
const byId=new Map(rows.map(row=>[row.review_id,row]));
const key='source-review-KEY'; let saved={};
try {saved=JSON.parse(localStorage.getItem(key)||'{}');} catch(e) {}
for(const el of inputs){const row=byId.get(el.dataset.rid); el.value=row[el.dataset.field]||((saved[row.review_id]||{})[el.dataset.field])||'';}
function remember(){const state={};for(const el of inputs){const row=byId.get(el.dataset.rid); row[el.dataset.field]=el.value;(state[row.review_id]??={})[el.dataset.field]=el.value;}try{localStorage.setItem(key,JSON.stringify(state));}catch(e){}}
for(const el of inputs)el.addEventListener('input',remember);
function quoted(value){return '"'+String(value??'').replaceAll('"','""')+'"';}
document.getElementById('download').onclick=()=>{remember();const human=fields.filter(f=>f.startsWith('human_'));
for(const row of rows){if(human.some(f=>!row[f])){alert('Complete all human fields for review '+row.review_id);return;}
if(human.some(f=>['fail','uncertain'].includes(row[f]))&&!row.notes.trim()){alert('Add a reason for review '+row.review_id);return;}}
const csv=[fields.map(quoted).join(','),...rows.map(row=>fields.map(f=>quoted(row[f])).join(','))].join('\n');
const blob=new Blob([csv+'\n'],{type:'text/csv;charset=utf-8'});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='source_spotcheck_completed.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
'''.replace("PAYLOAD", payload).replace("KEY", key)
    page = '''<!doctype html><meta charset="utf-8"><title>Private human source review</title>
<style>body{max-width:1200px;margin:30px auto;font-family:Arial;line-height:1.5}article{border-top:2px solid #aaa;padding:20px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere}.columns{display:grid;grid-template-columns:1fr 1fr;gap:24px}.controls{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}label{display:block}select,textarea{display:block;width:100%;padding:7px}.toolbar{position:sticky;top:0;background:#fff6d5;padding:14px}</style>
<h1>Human source verification — 20 reviews</h1><p>This private file contains account links. Do not upload it.
Machine checks are evidence, not human labels. Review each row yourself. Short/meme text can have
correct source fidelity: choose meaningful=no while source overall=pass when appropriate.
This is source checking, not the aspect/sentiment gold-label exercise.</p>
<div class="toolbar"><button id="download">Download completed CSV</button>
After checking all 20, save the downloaded contents as the original source_spotcheck_template.csv in the team handoff. Only human CSV fields change; do not edit JSON/JSONL manifests. Draft choices are kept in this browser when local storage is available.</div>'''
    destination = private / "team_handoff_human_review_20261209.html"
    atomic_text(destination, page + "\n".join(cards) + "<script>" + javascript + "</script>")
    print("Private local human form: " + str(destination))
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", type=Path, required=True)
    parser.add_argument("--evidence-dir", type=Path, required=True)
    args = parser.parse_args()
    prepare(args.dataset_dir, args.evidence_dir)
