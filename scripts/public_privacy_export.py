"""Versioned redaction of Steam account identifiers embedded in review prose.

Only unpublished export copies are transformed. The acquisition checkpoint stays
unchanged, and the exact source rows/manifest are archived with Windows DPAPI
outside the repository before any transformed export can be published.
"""

import hashlib
import json
import os
from pathlib import Path
import re

from steam_crawler import ROOT, atomic_text, utc_now, write_json
from steam_history_sampler import dpapi, save_private

VERSION = "steam-public-text-redaction-v1"
PROFILE = re.compile(r'''(?:https?://)?(?:www\.)?steamcommunity\.com/(?:profiles/[0-9]{17}|id/[^\s/"'<>?#\]\)]+)[^\s"'<>\]\)]*''', re.I)
STEAM_ID = re.compile(r"(?<![a-fA-F0-9])765611[0-9]{11}(?![a-fA-F0-9])")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def redact_text(text):
    text, urls = PROFILE.subn("[REDACTED_STEAM_PROFILE]", text)
    text, ids = STEAM_ID.subn("[REDACTED_STEAM_ID]", text)
    return text, {"profile_urls": urls, "standalone_steam_ids": ids}


def archive_source(raw, manifest_bytes):
    archive_id = digest(raw + b"\0" + manifest_bytes)
    private = Path(os.environ["LOCALAPPDATA"]) / "WebMining/private_sampling"
    if private.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError("Private source archive must be outside the repository")
    destination = private / ("publication_source_" + archive_id + ".dpapi")
    payload = {"discovered_reviews_jsonl": raw.decode("utf-8"),
               "sampling_manifest_json": manifest_bytes.decode("utf-8")}
    if destination.exists():
        if json.loads(dpapi(destination.read_bytes(), decrypt=True)) != payload:
            raise ValueError("Existing private source archive differs")
    else:
        save_private(destination, payload)
    return archive_id


def prepare_public_copy(output):
    """Transform only prose fields; retain every row, ID, label and time field."""
    output = Path(output)
    source_path = output / "discovered_reviews.jsonl"
    raw = source_path.read_bytes()
    manifest_bytes = (output / "sampling_manifest.json").read_bytes()
    manifest = json.loads(manifest_bytes)
    if digest(raw) != manifest["data_sha256"]:
        raise ValueError("Source bytes differ from original manifest before privacy export")
    if manifest.get("public_export_version"):
        raise ValueError("Publish from the acquisition checkpoint, not an existing transformed export")
    public_lines, edits = [], []
    for line in raw.decode("utf-8").splitlines(keepends=True):
        if not line.strip():
            public_lines.append(line)
            continue
        row = json.loads(line)
        changed = False
        for field in ("text", "title"):
            original = row.get(field, "")
            replacement, counts = redact_text(original)
            if replacement != original:
                row[field] = replacement
                changed = True
                edits.append({"review_id": row["review_id"], "field": field, "counts": counts,
                              "source_field_sha256": digest(original.encode()),
                              "public_field_sha256": digest(replacement.encode())})
        public_lines.append(json.dumps(row, ensure_ascii=False) + "\n" if changed else line)
    if not edits:
        return None
    archive_id = archive_source(raw, manifest_bytes)
    public = "".join(public_lines)
    proof = {"version": VERSION, "created_at_utc": utc_now(),
             "policy": "Redact only Steam profile URLs/account IDs in text/title. No row, interaction, timestamp or selection rule is removed or changed.",
             "source_data_sha256": digest(raw), "source_sampling_manifest_sha256": digest(manifest_bytes),
             "public_data_sha256": digest(public.encode("utf-8")),
             "changed_reviews": len({entry["review_id"] for entry in edits}),
             "changed_fields": len(edits), "redactions": edits,
             "private_source_archive_id": archive_id,
             "private_source_storage": "Windows DPAPI outside repository; original source retained for authorized local replay"}
    atomic_text(source_path, public)
    write_json(output / "privacy_transform_manifest.json", proof)
    manifest.update(public_export_version=VERSION, collected_data_sha256=digest(raw),
                    original_sampling_manifest_sha256=digest(manifest_bytes),
                    data_sha256=proof["public_data_sha256"],
                    privacy_transform_manifest="privacy_transform_manifest.json")
    write_json(output / "sampling_manifest.json", manifest)
    return proof
