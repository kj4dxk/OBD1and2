# Annotated diagnostic database

The **Database** sidebar page is an additional OBD1and2 feature for both
diagnostic systems. Existing ALDL text logs, OBD-II JSONL captures, startup
history, MQTT and map files retain their existing roles and formats.

`OBD1and2-database/diagnostics.sqlite3` lives beside the executable. A background
worker reads the existing log folders at startup and approximately every two
seconds. It catches up after the app was closed, imports newly created logs,
and follows appended complete rows. It does not open vehicle adapters or write
to recordings. Database errors appear on the Database page and do not stop
raw acquisition or logging. The database contains private vehicle information;
it is not included in Git, release assets or the executable.

## Annotations

The page lists annotations, original report text, provenance and confidence.
Select a row to read its details. To add a note, choose **Note**, **Stall**,
**Hesitation** or **Key off**, use the latest sample time or enter a timestamp,
write the description and select **Save annotation**. A user's label records
their report; it is not an automatically proven diagnosis.
**Use selected event** copies a selected observation's timestamp and recording
reference into the new-note form without changing the existing annotation.

Manual notes are also appended to the separate `annotations.jsonl` journal in
the database folder before indexing. This allows the database to recover the
notes after a rebuild. Historical reports are retained verbatim as artifacts,
including their source paths, content hashes and revisions. Text reports with
multiple recordings remain report-level annotations when a unique recording
cannot be established. Explicit dated markers and structured event JSON are
also indexed individually. Imported event candidates retain an unconfirmed
classification. Correcting a report creates another revision instead of
silently rewriting its historical contents.

The importer conservatively adds observations for a reported RPM transition
to zero, a deep recovered-RPM-dip candidate, and a voltage power-down pattern.
These retain the preceding/current samples and timing limitations. They are
not assertions of a failed component, driver key action or a stall's cause.
For example, a quick key cycle or an ignition-feed interruption between
received frames cannot be excluded by an RPM-zero observation.

Stopped RPM first seen after a power-down is labeled as a power-up/restart
observation; stopped RPM across a recording gap longer than five seconds has
unknown onset. Neither is counted as a newly observed continuous powered
engine stop. Historical automatic observations receive an additional
classification review without changing their original annotation or source
samples. `reviewed_events` exposes the current interpretation and original
label; the Database page includes both and the review's evidence. Power-down
patterns do not prove the driver turned the key: ignition-feed loss can look
similar. Driver recollections remain separate user notes.

## Import and provenance

Additional folders/files can be imported with the standalone executable:

```powershell
.\OBD1and2.exe --database-import --database '.\OBD1and2-database\diagnostics.sqlite3' --logs 'D:\Old recordings' --annotations 'D:\Diagnostic notes' --report '.\database-import-report.json'
```

`--logs` and `--annotations` can be repeated. Source roots are saved in the
database and revisited by the app. Source mode offers the same command with
`python -m obd1and2.archive`. Reports, JSON, CSV and supporting PNG/PDF artifacts
in annotation roots are preserved; source code and unrelated file types are
not imported. Unknown or invalid decoder sidecars leave their original sample
columns/raw payload indexed with unresolved decoding, rather than guessing.

ALDL decoding uses each recording's sidecar. Untagged matching 23-byte/20-byte
headers use explicitly labeled A179/A058 assumptions; a header/frame length
does not prove the ECU's identity. Logged columns are retained in their original
order, including duplicate legacy headings; decoded values and decoder/version
provenance are stored separately. ALDL timestamps use the filename plus logged
elapsed time, with an explicitly unspecified original local UTC offset. OBD-II
timestamps retain the offset in each original record. These must not be treated
as one universally synchronized clock without additional timezone information.

Transactions commit sample inserts and import cursors together. Incomplete
trailing rows are retried after more bytes arrive; complete malformed rows are
retained in `import_errors`, and later valid rows can still be imported. Exact
copies with the same session filename and decoding are indexed once with
multiple source references. Different session filenames remain distinct even
if empty or otherwise identical. Rewritten/truncated/diverging sources receive
a new generation, preserving previous samples and annotations. No repair or
truncation is performed on a raw file.

Useful SQL tables/views:

| Name | Contents |
| --- | --- |
| `recordings`, `sources` | Sessions, source aliases/generations, hashes, import offsets and decoder provenance |
| `samples` | Original payload/column values, decoded JSON, indexed measurements and timing-quality flags |
| `aldl_samples` | ALDL sample view with INT/BLM fuel correction percentages, nominal zero |
| `annotations`, `annotated_events` | User notes, imported reports/event candidates, observations and exact sample links when known |
| `event_classifications`, `reviewed_events` | Reviewed stop classifications, original labels, rule version and evidence |
| `artifacts`, `artifact_sources` | Original report/data/figure bytes and source references |
| `import_errors`, `problems` | Invalid rows or unavailable sources that need attention |

The database uses SQLite WAL transactions. Close OBD1and2 before copying its
database folder for backup, or use SQLite's backup API for a live snapshot.
Do not delete WAL files from an active database. Keep the annotation journal
and original notes/recordings when rebuilding an archive. An unsupported or
corrupt database is reported and left in place, never silently overwritten.

## Store and forward

On **Database**, enter an absolute network folder and tap **Enable sync / save
folder**. The destination and enabled state are saved locally in
`OBD1and2-database/sync.json`. **Pause sync** retains pending work. Windows must
already have access to the share; passwords are not stored in this file.

Capture continues in the existing local raw files. A local worker stages byte
snapshots into `OBD1and2-database/outbox/` and records pending work in
`forward-queue.sqlite3`. A separate sender retries an unavailable destination
approximately every 15 seconds. Closing and reopening OBD1and2 resumes the
durable queue. No network calls run in vehicle acquisition or database indexing.
Forwarding runs while OBD1and2 is open; it is not a Windows background service.

The destination contains:

- `raw/ALDL/` and `raw/OBD-II/`: copies of the existing capture files and ALDL
  decoder sidecars. Imported older sources use `raw/imported/` with separate
  source-folder identifiers.
- `database/diagnostics.sqlite3`: a consistent SQLite backup made with the
  backup API, including annotations and preserved report artifacts. Changes
  are snapshotted at most once per minute, and again on rescan and graceful
  shutdown. An open database or its WAL is never copied as an ordinary file.
- `database/annotations.jsonl`: the separate note-recovery journal.
- `manifest.json`: source references and SHA-256 hashes for queued snapshots.
  Individual files are published separately; this is not an atomic directory
  snapshot.

Uploads use unique temporary `.part` files, verify their bytes, then rename
them into place. An interrupted upload leaves the previous complete remote
file intact. Differing unowned files receive conflict copies rather than being
overwritten. Appended raw snapshots can advance an exact remote prefix; a
rewritten local capture retains its earlier generation. A file still being
written may include an incomplete final row, just like its local original;
the next successful snapshot catches up.

The page reports queued files, size and sync errors. Pending snapshots consume
local disk space until forwarding succeeds; the current snapshot is also kept
locally for recovery/retry. Successful forwarding never deletes original raw
files. Restoring data is a separate explicit operation; remote files are not
merged back automatically. Close OBD1and2 before moving or manually cleaning
the queue. A blocked Windows network call does not delay app shutdown; its
unfinished job remains pending for the next run.
