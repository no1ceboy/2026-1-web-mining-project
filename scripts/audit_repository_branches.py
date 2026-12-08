"""Read every tracked blob in local/remote branches and record review coverage.

JSONL and CSV are parsed in full, Python is parsed as an AST, and PDF text is
extracted with pypdf. Identical blobs shared by branches are inspected once.
This inventory establishes file coverage, not semantic approval of every model.
"""

import ast
import csv
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import subprocess

from steam_crawler import ROOT, utc_now, write_json


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def audit():
    refs = git("for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes/origin").decode().splitlines()
    refs = [ref for ref in refs if ref != "refs/remotes/origin/HEAD"]
    branches, blobs = [], {}
    for ref in refs:
        files = []
        for entry in git("ls-tree", "-rl", ref).decode().splitlines():
            metadata, path = entry.split("\t", 1)
            mode, kind, oid, size = metadata.split()
            if kind != "blob":
                raise ValueError(f"Uninspected non-blob: {ref}:{path}")
            files.append({"path": path, "blob": oid})
            blobs.setdefault(oid, {"bytes": int(size), "locations": []})["locations"].append({"ref": ref, "path": path})
        included = subprocess.run(["git", "merge-base", "--is-ancestor", ref, "origin/main"], cwd=ROOT).returncode
        if included not in {0, 1}:
            raise ValueError("Cannot establish branch ancestry")
        branches.append({"ref": ref, "commit": git("rev-parse", ref).decode().strip(),
                         "included_in_origin_main": included == 0, "files": files})
    for oid, info in blobs.items():
        data = git("cat-file", "blob", oid)
        info["sha256"] = hashlib.sha256(data).hexdigest()
        suffix = PurePosixPath(info["locations"][0]["path"]).suffix
        if suffix == ".pdf":
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(data))
            texts = [page.extract_text() or "" for page in reader.pages]
            info.update(method="PDF text extraction", pages=len(texts), extracted_characters=sum(map(len, texts)), read_complete=True)
            if any(not text.strip() for text in texts):
                raise ValueError("A PDF page has no extracted text; visual review required")
            continue
        text = data.decode("utf-8-sig")
        info.update(method="full UTF-8 read", lines=len(text.splitlines()))
        if suffix == ".json":
            parsed = json.loads(text)
            info.update(method="full JSON parse", root_type=type(parsed).__name__, entries=len(parsed))
            if isinstance(parsed, dict):
                info["keys"] = sorted(parsed)
        elif suffix == ".jsonl":
            rows = [json.loads(line) for line in text.splitlines() if line.strip()]
            info.update(method="every JSONL row parsed", rows=len(rows),
                        fields=sorted({key for row in rows for key in row}))
            if rows and all("review_id" in row for row in rows):
                info["unique_review_ids"] = len({row["review_id"] for row in rows})
                info["unique_users"] = len({row.get("user_id") for row in rows})
                info["unique_items"] = len({row.get("item_id") for row in rows})
        elif suffix == ".csv":
            reader = csv.DictReader(io.StringIO(text, newline=""))
            rows = list(reader)
            if any(None in row for row in rows):
                raise ValueError("CSV row has more fields than its header")
            info.update(method="every CSV row parsed", rows=len(rows), fields=reader.fieldnames)
        elif suffix == ".py":
            tree = ast.parse(text)
            info.update(method="full Python AST parse", definitions=[node.name for node in ast.walk(tree)
                        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))])
        elif suffix in {".md", ".tex"}:
            info["headings"] = [line for line in text.splitlines() if line.startswith("#") or line.startswith("\\section")]
        info["read_complete"] = True
    output = ROOT / "outputs/repository_audit/branch_files.json"
    result = {"audited_at_utc": utc_now(), "scope": "All current local and origin branch tips; identical blobs read once",
              "semantic_review_scope": "Collection instructions and cross-workstream data interfaces; inventory parsing alone does not approve model correctness",
              "branches": branches, "unique_blobs": len(blobs), "total_unique_bytes": sum(info["bytes"] for info in blobs.values()),
              "file_inspections": blobs}
    write_json(output, result)
    print(json.dumps({"branches": [{"ref": branch["ref"], "commit": branch["commit"], "files": len(branch["files"])} for branch in branches],
                      "unique_blobs": len(blobs), "unique_bytes": result["total_unique_bytes"], "output": str(output)}, indent=2))


if __name__ == "__main__":
    audit()
