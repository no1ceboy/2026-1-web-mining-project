# Versioned Public Text Privacy Export

Collection checkpoint `steam_history_full_v2` reached 110 attempted profiles and
984 source rows on 8 December. Publication was correctly rejected because review
15081440 contained a Steam profile URL in its prose. That record is outside the
selected cohort, but source exports must satisfy the same privacy policy.

The acquisition checkpoint and all earlier published snapshots remain unchanged.
The publisher now prepares a separately named immutable export using
`steam-public-text-redaction-v1` before building downstream views:

1. Validate the original observation bytes against the original manifest.
2. Detect Steam profile URLs and account IDs in `text` and `title` only.
3. Archive exact original source rows and the original manifest using Windows
   DPAPI outside Git, under `%LOCALAPPDATA%/WebMining/private_sampling/`.
4. Replace matching prose spans with `[REDACTED_STEAM_PROFILE]` or
   `[REDACTED_STEAM_ID]` in the unpublished export copy. Retain every row, review
   ID, hashed reviewer ID, item ID, label, timestamp and collection status.
5. Record the public export version, original/public hashes, changed review IDs,
   field hashes, span counts and private archive ID in
   `privacy_transform_manifest.json`. No original account value is published.
6. Build views from the public source copy, bind the transformation manifest into
   the split hashes, and run the unchanged identifier scan plus integrity checks.

The public manifest's `data_sha256` identifies its actual exported bytes;
`collected_data_sha256` and `original_sampling_manifest_sha256` identify the
untouched acquisition input. `public_export_version` is an additional version
dimension alongside the collection's dataset version. Public copies cannot be
used as collector resume directories.

This is a documented derived export, not a repair of source hashes. Failure to
archive the source aborts publication before any prose is transformed. Identifiers
in structured fields or other files still fail verification; the privacy check
is never disabled. The encrypted source permits exact replay on the authorized
collection machine. Public consumers can inspect counts and hashes but cannot
reconstruct the removed spans from the published copy.

Only the original profile URL in one non-cohort review needed masking at the
110-profile checkpoint. Its cohort, graphs, targets and opinion-text views are
unchanged. Later batches may contain redactions in selected reviews; opinion
mining and source checks must then use the declared public text version and
recognize the markers. Human source checks, final split approval and aspect-label
validation remain separate acceptance requirements.
