# Public data and privacy

The project uses public Steam reviews. User identifiers in the published data are
consistently hashed so that review histories can be linked within the study.
Hashing is pseudonymization, not a guarantee of anonymity.

The public export applies the recorded text-redaction policy to matching Steam
profile URLs and account identifiers in review text. The transformation manifest
records which fields were changed and the associated hashes. Private account
lookup information and mutable collection state are not published in the
repository.

The published dataset and its metadata are in
[`outputs/steam_history_reserve_handoff_20261209/`](../outputs/steam_history_reserve_handoff_20261209/).
The `privacy_transform_manifest.json` file describes the public export, and
`snapshot_manifest.json` records the published input files and their hashes.
