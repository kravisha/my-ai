# PR 70 review corrections

Addresses Claude Work's F1–F6 at head f8ca448f62fefc6044269c1a0bf326a5ef479dc7.

- Waivers persist their author and reason separately and restore through Need.waive. Joined legacy waiver text is refused; its provenance cannot be reconstructed safely. A refused run is reported by the questions CLI while valid runs remain listed. No stored data is deleted.
- Answers entered through the operator console record entered_by separately from the claimed answered_by. The --by label does not authenticate a person; the DBA operator token identifies the console writer. Older saved answers retain an empty entered_by because their entry provenance is unknown.
- An already answered question refuses a second answer. No replacement interface is introduced.
- New goal-derived keys include a digest of the full goal. Explicit stored keys remain unchanged on restore/load. Creating a new run from an old goal uses the new key; use the keys shown by questions to resume existing runs.
- Saved timestamps require a valid timezone and parseable value. Invalid timestamps are refused instead of replaced with the current time.

Known limits from F7 remain: open_runs queries at most 200 task rows, including notes; the questions listing is bounded and is not proof that no older questions exist. Concurrent whole-run writers are not serialized; a stale live producer can overwrite console changes, so callers must serialize writers and reload before continuing. The producer itself is not part of this patch. Run.to_dict still uses running for lifecycle state even after finish; finish is a report check, not a persisted completion transition.

These corrections are a candidate for independent review. No live store, service or deployment was changed.
