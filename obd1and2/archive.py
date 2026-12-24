"""Additive, read-only log indexing and provenance-preserving annotations.

Raw acquisition never depends on this database. Only this module's worker owns
its SQLite connection; raw logs and imported documents are opened read-only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import os
import re
import sqlite3
import threading
import time
import uuid
from contextlib import closing
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from g2500_aldl.decoder import DecoderConfig, decode_frame

SCHEMA_VERSION = 1
LOG_NAME = re.compile(r'^\d{8}_\d{6}_LOG\.txt$')
LOG_REFERENCE = re.compile(r'\d{8}_\d{6}_LOG\.txt|OBD2_\d{8}_\d{6}_\d+_LOG\.jsonl')
EVENT_FILES = re.compile(r'stop|event|idle-dip|moving-rpm-drop|pullaway|dtc-change', re.I)
DOCUMENT_SUFFIXES = {'.txt', '.md', '.json', '.jsonl', '.csv', '.png', '.pdf'}


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')


def packed(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def normalized(path):
    return os.path.normcase(str(Path(path).resolve()))


def default_path():
    from g2500_aldl.storage import application_directory
    return application_directory() / 'OBD1and2-database' / 'diagnostics.sqlite3'


SCHEMA = """
CREATE TABLE IF NOT EXISTS roots(
 path TEXT NOT NULL, kind TEXT NOT NULL, recursive INTEGER NOT NULL DEFAULT 1,
 required INTEGER NOT NULL DEFAULT 1,
 PRIMARY KEY(path,kind));
CREATE TABLE IF NOT EXISTS recordings(
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, protocol TEXT NOT NULL,
 started_at TEXT, time_basis TEXT NOT NULL, header_json TEXT NOT NULL,
 decoder_json TEXT NOT NULL, decoder_basis TEXT NOT NULL,
 decoder_version TEXT NOT NULL, content_sha256 TEXT, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS recording_hash ON recordings(protocol,content_sha256);
CREATE TABLE IF NOT EXISTS sources(
 id INTEGER PRIMARY KEY, path TEXT NOT NULL, generation INTEGER NOT NULL,
 recording_id INTEGER NOT NULL REFERENCES recordings(id),
 indexed_bytes INTEGER NOT NULL, last_line INTEGER NOT NULL,
 prefix_sha256 TEXT NOT NULL, observed_size INTEGER NOT NULL,
 mtime_ns INTEGER NOT NULL, updated_at TEXT NOT NULL,
 UNIQUE(path,generation));
CREATE INDEX IF NOT EXISTS source_recording ON sources(recording_id);
CREATE TABLE IF NOT EXISTS samples(
 id INTEGER PRIMARY KEY, recording_id INTEGER NOT NULL REFERENCES recordings(id),
 line_number INTEGER NOT NULL, timestamp TEXT, elapsed_seconds REAL,
 record_type TEXT NOT NULL, raw_hex TEXT, logged_json TEXT NOT NULL,
 decoded_json TEXT, rpm REAL, map_kpa REAL, tps_voltage REAL,
 iac_steps REAL, battery_voltage REAL, pump_voltage REAL, oxygen_voltage REAL,
 speed_mph REAL, integrator REAL, block_learn REAL, closed_loop INTEGER,
 prom_id INTEGER, gap_seconds REAL, quality_json TEXT NOT NULL,
 UNIQUE(recording_id,line_number));
CREATE INDEX IF NOT EXISTS sample_time ON samples(timestamp);
CREATE INDEX IF NOT EXISTS sample_rpm ON samples(recording_id,rpm);
CREATE TABLE IF NOT EXISTS import_errors(
 source_id INTEGER NOT NULL REFERENCES sources(id), line_number INTEGER NOT NULL,
 message TEXT NOT NULL, original_line BLOB NOT NULL,
 PRIMARY KEY(source_id,line_number));
CREATE TABLE IF NOT EXISTS artifacts(
 id INTEGER PRIMARY KEY, sha256 TEXT NOT NULL UNIQUE, content BLOB NOT NULL,
 text_content TEXT, imported_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS artifact_sources(
 path TEXT NOT NULL, artifact_id INTEGER NOT NULL REFERENCES artifacts(id),
 size INTEGER NOT NULL, mtime_ns INTEGER NOT NULL, imported_at TEXT NOT NULL,
 PRIMARY KEY(path,artifact_id));
CREATE TABLE IF NOT EXISTS annotations(
 id TEXT PRIMARY KEY, recording_id INTEGER REFERENCES recordings(id),
 sample_id INTEGER REFERENCES samples(id), recording_ref TEXT, occurred_at TEXT,
 kind TEXT NOT NULL, origin TEXT NOT NULL, confidence TEXT NOT NULL,
 title TEXT NOT NULL, body TEXT NOT NULL,
 artifact_id INTEGER REFERENCES artifacts(id), locator TEXT,
 created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS annotation_time ON annotations(occurred_at);
CREATE TABLE IF NOT EXISTS event_classifications(
 annotation_id TEXT PRIMARY KEY REFERENCES annotations(id),
 kind TEXT NOT NULL,title TEXT NOT NULL,confidence TEXT NOT NULL,
 evidence_json TEXT NOT NULL,version INTEGER NOT NULL,reviewed_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS problems(
 path TEXT PRIMARY KEY, message TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE VIEW IF NOT EXISTS annotated_events AS
 SELECT a.*, r.name AS recording_name, s.line_number, s.elapsed_seconds,
 s.rpm, s.map_kpa, s.iac_steps, s.battery_voltage
 FROM annotations a LEFT JOIN recordings r ON r.id=a.recording_id
 LEFT JOIN samples s ON s.id=a.sample_id;
CREATE VIEW IF NOT EXISTS aldl_samples AS
 SELECT s.*,r.name AS recording_name,r.decoder_basis,r.decoder_version,r.time_basis,
 (s.integrator/128.0-1)*100 AS int_correction_percent,
 (s.block_learn/128.0-1)*100 AS blm_correction_percent,
 (s.integrator*s.block_learn/16384.0-1)*100 AS combined_correction_percent
 FROM samples s JOIN recordings r ON r.id=s.recording_id
 WHERE s.record_type='aldl_frame';
CREATE VIEW IF NOT EXISTS reviewed_events AS
 SELECT a.id,a.recording_id,a.sample_id,a.recording_ref,a.occurred_at,
 coalesce(c.kind,a.kind) AS kind,a.origin,coalesce(c.confidence,a.confidence) AS confidence,
 coalesce(c.title,a.title) AS title,a.body,a.artifact_id,a.locator,a.created_at,
 a.kind AS original_kind,a.title AS original_title,c.evidence_json AS classification_evidence,
 r.name AS recording_name
 FROM annotations a LEFT JOIN event_classifications c ON c.annotation_id=a.id
 LEFT JOIN recordings r ON r.id=a.recording_id;
"""


def stop_observation(current,previous):
    """Distinguish onset in continuous data from stopped RPM on resuming data."""
    if previous.get('battery_voltage',0)<=1:
        return 'power_up_observation','Stopped RPM on power-up / restart','power-up observation; not evidence of a new stall'
    if (current.get('gap_seconds') or 0)>5:
        return 'gap_stop_observation','Stopped RPM after data gap; onset unknown','recording gap; stall versus key action unresolved'
    return 'engine_stop_candidate','Engine stopped; voltage still reported','unconfirmed signal pattern'


class SourceRevision(Exception):
    pass


class ArchiveStore:
    """Thread-confined database writer; all imports are repeatable and additive."""
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path, timeout=1)
        self.db.row_factory = sqlite3.Row
        try:
            version = self.db.execute('PRAGMA user_version').fetchone()[0]
            if version not in (0, SCHEMA_VERSION):
                raise ValueError(f'Unsupported database schema {version}; database left intact')
            application_id=self.db.execute('PRAGMA application_id').fetchone()[0]
            if application_id not in (0,0x4F424431):
                raise ValueError('This database belongs to another application; left intact')
            if version==0 and self.db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchone():
                raise ValueError('Existing database is not an OBD1and2 archive; left intact')
            self.db.execute('PRAGMA foreign_keys=ON')
            self.db.execute('PRAGMA journal_mode=WAL')
            self.db.execute('PRAGMA synchronous=FULL')
            self.db.executescript(SCHEMA)
            self.db.execute(f'PRAGMA user_version={SCHEMA_VERSION}')
            self.db.execute('PRAGMA application_id=1329742897')
            self.db.commit()
        except BaseException:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def add_root(self, path, kind='logs', recursive=True, required=True):
        if kind not in ('logs', 'annotations'):
            raise ValueError('Root kind must be logs or annotations')
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO roots VALUES(?,?,?,?)',
                            (normalized(path), kind, int(recursive), int(required)))

    def problem(self, path, error):
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO problems VALUES(?,?,?)',
                            (str(path), str(error), utc_now()))

    def clear_problem(self, path):
        self.db.execute('DELETE FROM problems WHERE path=?', (str(path),))

    @staticmethod
    def configuration(path, fields):
        metadata = path.with_suffix('.meta.toml')
        if metadata.exists():
            import tomllib
            try:
                with metadata.open('rb') as f:
                    cfg = DecoderConfig(**tomllib.load(f)['decoder'])
                if list(cfg.fields) != fields:
                    raise ValueError('Decoder sidecar does not match RAW column order')
            except (OSError, ValueError, KeyError, TypeError) as exc:
                return None, 'unresolved decoder sidecar: ' + str(exc)
            return cfg, 'sidecar'
        # These are explicitly identified assumptions, not automatic ECU identity.
        from g2500_aldl._tables import FIELDS
        if fields == list(FIELDS):
            return DecoderConfig(data_standard='a179'), 'assumed A179 for untagged 23-byte log'
        if fields == list(FIELDS[:20]):
            return DecoderConfig(data_standard='a058'), 'assumed A058 for untagged 20-byte log'
        return None, 'unresolved profile; original columns preserved'

    def ingest_log(self, path, force_revision=False):
        path = Path(path)
        key = normalized(path)
        stat = path.stat()
        protocol = 'obd2' if path.name.startswith('OBD2_') and path.suffix == '.jsonl' else 'aldl'
        prior = self.db.execute('SELECT * FROM sources WHERE path=? ORDER BY generation DESC LIMIT 1',
                                (key,)).fetchone()
        # Metadata is inspected even when a raw log has not grown.
        cfg = None
        with path.open('rb') as f:
            data = f.read(stat.st_size)
        end = data.rfind(b'\n') + 1
        if not end:
            return 0  # An incomplete first line is retried, never repaired in place.
        complete = data[:end]
        lines = complete.splitlines(keepends=True)
        if protocol == 'aldl':
            header = next(csv.reader([lines[0].decode('utf-8-sig').rstrip('\r\n')], delimiter='\t'))
            fields = [c[4:] for c in header if c.startswith('RAW:')]
            if header.count('Time') != 1 or not fields:
                raise ValueError('Missing Time or RAW columns')
            cfg, basis = self.configuration(path, fields)
            config_json = packed(asdict(cfg)) if cfg else '{}'
            started = datetime.strptime(path.name, '%Y%m%d_%H%M%S_LOG.txt')
            time_basis = 'filename plus elapsed seconds; local time, UTC offset not recorded'
        else:
            header = []
            config_json, basis, started = '{}', 'OBD-II records retain logged decoding', None
            time_basis = 'timestamp in each original JSON record'
        signature = digest(complete)
        old_recording = self.db.execute('SELECT * FROM recordings WHERE id=?',
                                        (prior['recording_id'],)).fetchone() if prior else None
        reuse = (prior is not None and not force_revision and prior['indexed_bytes'] <= len(data)
                 and digest(data[:prior['indexed_bytes']]) == prior['prefix_sha256']
                 and old_recording['decoder_json'] == config_json
                 and old_recording['header_json'] == packed(header))
        if reuse and prior['indexed_bytes'] == end:
            if prior['observed_size']==stat.st_size and prior['mtime_ns']==stat.st_mtime_ns:
                return 0
            with self.db:
                self.db.execute('UPDATE sources SET observed_size=?,mtime_ns=?,updated_at=? WHERE id=?',
                                (stat.st_size, stat.st_mtime_ns, utc_now(), prior['id']))
                self.clear_problem(key)
            return 0
        try:
            with self.db:
                offset, line_number = (prior['indexed_bytes'], prior['last_line']) if reuse else ((len(lines[0]), 1) if protocol == 'aldl' else (0, 0))
                if reuse:
                    recording, source = prior['recording_id'], prior['id']
                else:
                    duplicate = self.db.execute('SELECT id FROM recordings WHERE protocol=? AND name=? AND content_sha256=? AND decoder_json=? AND header_json=? LIMIT 1',
                        (protocol, path.name, signature, config_json, packed(header))).fetchone()
                    if duplicate:
                        recording = duplicate['id']
                    else:
                        from g2500_aldl import __version__
                        recording = self.db.execute('INSERT INTO recordings(name,protocol,started_at,time_basis,header_json,decoder_json,decoder_basis,decoder_version,content_sha256,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',
                            (path.name, protocol, started.isoformat() if started else None, time_basis,
                             packed(header), config_json, basis, __version__, signature, utc_now())).lastrowid
                    generation = prior['generation'] + 1 if prior else 1
                    source = self.db.execute('INSERT INTO sources(path,generation,recording_id,indexed_bytes,last_line,prefix_sha256,observed_size,mtime_ns,updated_at) VALUES(?,?,?,?,?,?,?,?,?)',
                        (key, generation, recording, offset, line_number, digest(data[:offset]), stat.st_size, stat.st_mtime_ns, utc_now())).lastrowid
                    if duplicate:
                        self.db.execute('UPDATE sources SET indexed_bytes=?,last_line=?,prefix_sha256=? WHERE id=?',
                                        (end, len(lines), signature, source))
                        self.clear_problem(key)
                        return 0
                last = self.db.execute('SELECT * FROM samples WHERE recording_id=? AND line_number<=? ORDER BY line_number DESC LIMIT 1',
                                       (recording, line_number)).fetchone()
                previous = last['elapsed_seconds'] if last else None
                prior_sample = dict(last) if last else None
                added = 0
                for raw_line in complete[offset:].splitlines(keepends=True):
                    line_number += 1
                    try:
                        if protocol == 'aldl':
                            values = next(csv.reader([raw_line.decode('utf-8-sig').rstrip('\r\n')], delimiter='\t'))
                            if len(values) != len(header):
                                raise ValueError('Column count differs from header')
                            elapsed = float(values[header.index('Time')])
                            if not math.isfinite(elapsed) or elapsed < 0:
                                raise ValueError('Invalid elapsed time')
                            payload = bytes(int(values[i]) for i, c in enumerate(header) if c.startswith('RAW:'))
                            delta = elapsed - previous if previous is not None else None
                            quality = []
                            if delta == 0: quality.append('same_receive_timestamp')
                            if delta is not None and delta < 0: quality.append('time_reversed')
                            if delta is not None and delta > 4: quality.append('recording_gap')
                            decoded, snapshot = None, None
                            if cfg:
                                try:
                                    snapshot = decode_frame(payload, cfg)
                                    decoded = snapshot.to_dict()
                                except (ValueError, IndexError, KeyError) as exc:
                                    quality.append('decode_error: ' + str(exc))
                            else:
                                quality.append('unresolved_decoder')
                            record = dict(timestamp=(started + timedelta(seconds=elapsed)).isoformat(timespec='milliseconds'),
                                elapsed_seconds=elapsed, record_type='aldl_frame', raw_hex=payload.hex(),
                                logged_json=packed(values), decoded_json=packed(decoded) if decoded is not None else None,
                                gap_seconds=delta, quality_json=packed(quality))
                            if snapshot:
                                for column, attr in [('rpm','rpm'),('map_kpa','map_kpa'),('tps_voltage','tps_voltage'),
                                    ('iac_steps','iac_steps'),('battery_voltage','battery_voltage'),('pump_voltage','switch_voltage'),
                                    ('oxygen_voltage','oxygen_voltage'),('speed_mph','speed_mph'),('integrator','integrator'),
                                    ('block_learn','block_learn'),('closed_loop','closed_loop'),('prom_id','prom_id')]:
                                    record[column] = getattr(snapshot, attr, None)
                            previous = elapsed
                        else:
                            original = json.loads(raw_line)
                            if not isinstance(original, dict): raise ValueError('Expected JSON object')
                            record = dict(timestamp=original.get('time'), record_type=str(original.get('type','unknown')),
                                raw_hex=original.get('raw_hex'), logged_json=packed(original), decoded_json=packed(original),
                                quality_json='[]')
                            if original.get('type') == 'pid' and isinstance(original.get('value'), (int, float)):
                                column = {12:'rpm',11:'map_kpa',66:'battery_voltage'}.get(original.get('pid'))
                                if column: record[column] = original['value']
                        existing = self.db.execute('SELECT id,logged_json FROM samples WHERE recording_id=? AND line_number=?',
                                                    (recording, line_number)).fetchone()
                        if existing and existing['logged_json'] != record['logged_json']:
                            raise SourceRevision('An appended copy diverges from an indexed recording')
                        columns = ['recording_id','line_number',*record]
                        cursor = self.db.execute('INSERT OR IGNORE INTO samples('+','.join(columns)+') VALUES('+','.join('?' for _ in columns)+')',
                                                [recording,line_number,*record.values()])
                        added += cursor.rowcount
                        if protocol == 'aldl':
                            sample_id = existing['id'] if existing else cursor.lastrowid
                            self.observe(recording, sample_id, line_number, record, prior_sample)
                            prior_sample = record
                    except (ValueError, TypeError, UnicodeError, OverflowError, IndexError) as exc:
                        self.db.execute('INSERT OR REPLACE INTO import_errors VALUES(?,?,?,?)',
                                        (source, line_number, str(exc), raw_line))
                self.db.execute('UPDATE sources SET indexed_bytes=?,last_line=?,prefix_sha256=?,observed_size=?,mtime_ns=?,updated_at=? WHERE id=?',
                                (end, line_number, signature, stat.st_size, stat.st_mtime_ns, utc_now(), source))
                self.db.execute('UPDATE recordings SET content_sha256=? WHERE id=?', (signature, recording))
                self.clear_problem(key)
            return added
        except SourceRevision:
            if force_revision: raise
            return self.ingest_log(path, force_revision=True)

    def observe(self, recording, sample_id, line, current, previous):
        """Record signal patterns, never a diagnosis or a definitive key position."""
        if not previous: return
        rpm, old_rpm = current.get('rpm'), previous.get('rpm')
        voltage, old_voltage = current.get('battery_voltage'), previous.get('battery_voltage')
        if None in (rpm,old_rpm,voltage,old_voltage): return
        patterns = []
        if voltage <= 1 and old_voltage > 10:
            patterns.append(('power_down_candidate','Power-down signal pattern'))
        if voltage > 1 and rpm == 0 and old_rpm > 0:
            kind,title,_=stop_observation(current,previous)
            patterns.append((kind,title))
        if voltage > 1 and 0 < rpm < 500 and old_rpm >= 500 and old_rpm-rpm >= 100:
            patterns.append(('rpm_dip_candidate','Reported RPM dipped below 500'))
        for kind, title in patterns:
            fields=('timestamp','rpm','map_kpa','iac_steps','battery_voltage','pump_voltage','oxygen_voltage','gap_seconds','quality_json')
            body=packed(dict(previous={k:previous.get(k) for k in fields},
                current={k:current.get(k) for k in fields},
                limitation='Received samples only. A power interruption, key action, recording gap or transient may be missed; this is not a cause diagnosis.'))
            self.db.execute('INSERT OR IGNORE INTO annotations(id,recording_id,sample_id,occurred_at,kind,origin,confidence,title,body,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',
                (f'auto:{recording}:{line}:{kind}',recording,sample_id,current.get('timestamp'),kind,
                 'automatic_observation','unconfirmed signal pattern',title,body,utc_now()))

    def find_recording(self, name):
        if not name: return None
        row = self.db.execute('SELECT r.id FROM sources s JOIN recordings r ON r.id=s.recording_id WHERE s.path=? ORDER BY s.generation DESC LIMIT 1',
                              (normalized(name),)).fetchone() if ('/' in str(name) or '\\' in str(name)) else None
        if row: return row[0]
        candidates = self.db.execute('SELECT id FROM recordings WHERE name=?', (Path(name).name,)).fetchall()
        return candidates[0][0] if len(candidates) == 1 else None

    def annotation(self, *, identifier, kind, origin, confidence, title, body,
                   recording_path=None, occurred_at=None, artifact_id=None, locator=None, created_at=None):
        if not str(body).strip(): raise ValueError('Annotation text is empty')
        if occurred_at:
            datetime.fromisoformat(occurred_at.replace('Z','+00:00'))
        recording = self.find_recording(recording_path)
        sample = None
        if recording and occurred_at:
            # Exact timestamps only: no invented sub-sample linkage or timezone conversion.
            row = self.db.execute('SELECT id FROM samples WHERE recording_id=? AND timestamp=? LIMIT 1',
                                  (recording, occurred_at)).fetchone()
            sample = row[0] if row else None
        self.db.execute('INSERT OR IGNORE INTO annotations VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
            (identifier, recording, sample, str(recording_path) if recording_path else None, occurred_at, kind, origin, confidence,
             title, body, artifact_id, locator, created_at or utc_now()))

    @staticmethod
    def event_context(item):
        if not isinstance(item, dict): return None, None
        nested = next((item[k] for k in ('at','after','first_zero_sample','last_running_sample')
                       if isinstance(item.get(k), dict)), {})
        filename = item.get('file') or nested.get('file')
        stamp = next((value for value in (item.get('center'), item.get('when'), item.get('time'),
                    item.get('first_zero'), nested.get('when'), nested.get('time'), item.get('start'))
                    if isinstance(value, str) and re.match(r'^\d{4}-\d\d-\d\dT\d\d:', value)), None)
        return filename, stamp

    def ingest_artifact(self, path):
        path = Path(path)
        if path.stat().st_size > 64 * 1024 * 1024:
            raise ValueError('Artifact exceeds 64 MiB; split it or import recordings as logs')
        data = path.read_bytes()
        sha = digest(data)
        stat = path.stat()
        text = data.decode('utf-8-sig', errors='replace') if path.suffix.lower() in {'.txt','.md','.json','.jsonl','.csv'} else None
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO artifacts(sha256,content,text_content,imported_at) VALUES(?,?,?,?)',
                            (sha, data, text, utc_now()))
            artifact = self.db.execute('SELECT id FROM artifacts WHERE sha256=?', (sha,)).fetchone()[0]
            self.db.execute('INSERT INTO artifact_sources VALUES(?,?,?,?,?) ON CONFLICT(path,artifact_id) DO UPDATE SET size=excluded.size,mtime_ns=excluded.mtime_ns',
                            (normalized(path), artifact, stat.st_size, stat.st_mtime_ns, utc_now()))
            if text and path.suffix.lower() in {'.txt','.md'}:
                references = set(LOG_REFERENCE.findall(text))
                self.annotation(identifier=sha+':document', kind='report', origin='imported_analysis',
                    confidence='historical analysis; not independently confirmed', title=path.name, body=text,
                    artifact_id=artifact, locator='whole document',
                    recording_path=next(iter(references)) if len(references) == 1 else None)
                # Preserve explicit historical timestamp markers as individual notes.
                for index, match in enumerate(re.finditer(r'\b\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:\.\d+)?(?:[+-]\d\d:\d\d|Z)?',text)):
                    separator=text.rfind('\n\n',0,match.start())
                    lo=separator+2 if separator>=0 else 0
                    hi=text.find('\n\n',match.end())
                    paragraph=text[max(0,lo):hi if hi>=0 else len(text)]
                    local_refs=set(LOG_REFERENCE.findall(paragraph)) or references
                    self.annotation(identifier=sha+':marker:'+str(index),kind='historical_time_marker',origin='imported_analysis',
                        confidence='historical timestamp; see original note for timing uncertainty',title=path.name,
                        body=paragraph,occurred_at=match.group().replace(' ','T'),artifact_id=artifact,
                        locator=f'character {match.start()}',recording_path=next(iter(local_refs)) if len(local_refs)==1 else None)
            if text and path.suffix.lower() == '.json' and EVENT_FILES.search(path.stem):
                try: events = json.loads(text)
                except ValueError: events = None
                if isinstance(events, list):
                    for index, item in enumerate(events):
                        if not isinstance(item, dict): continue
                        filename, stamp = self.event_context(item)
                        self.annotation(identifier=sha+':'+str(index), kind='event_candidate', origin='imported_analysis',
                            confidence='historical event candidate; not a confirmed failure',
                            title=path.stem.replace('-',' '), body=packed(item), recording_path=filename,
                            occurred_at=stamp, artifact_id=artifact, locator=f'$[{index}]')
            self.clear_problem(normalized(path))

    def ingest_journal(self):
        path = self.path.parent / 'annotations.jsonl'
        if not path.exists(): return
        with path.open('rb') as f, self.db:
            for number, line in enumerate(f, 1):
                if not line.endswith(b'\n'): break
                try:
                    note = json.loads(line)
                    self.annotation(identifier=note['id'], kind=note['kind'], origin='user', confidence='user report',
                        title=note.get('title',note['kind']), body=note['body'],
                        recording_path=note.get('recording_path'), occurred_at=note.get('occurred_at'),
                        created_at=note.get('created_at'), locator=f'annotations.jsonl:{number}')
                except (ValueError, KeyError, TypeError) as exc:
                    self.db.execute('INSERT OR REPLACE INTO problems VALUES(?,?,?)',
                                    (str(path)+':'+str(number), str(exc), utc_now()))

    def scan(self):
        # Index logs before attaching imported notes to their recordings.
        roots = self.db.execute("SELECT * FROM roots ORDER BY CASE kind WHEN 'logs' THEN 0 ELSE 1 END,path").fetchall()
        seen = set()
        for root in roots:
            path = Path(root['path'])
            try:
                if not path.exists():
                    if not root['required']:
                        with self.db:self.clear_problem(str(path))
                        continue
                    raise FileNotFoundError('Source unavailable: '+str(path))
                paths = [path] if path.is_file() else (path.rglob('*') if root['recursive'] else path.glob('*'))
                for file in paths:
                    if not file.is_file() or normalized(file) in seen: continue
                    is_log = bool(LOG_NAME.fullmatch(file.name)) or (file.name.startswith('OBD2_') and file.name.endswith('_LOG.jsonl'))
                    if root['kind'] == 'logs' and not is_log: continue
                    if root['kind'] == 'annotations' and (file.suffix.lower() not in DOCUMENT_SUFFIXES or is_log): continue
                    seen.add(normalized(file))
                    try:
                        if root['kind'] == 'logs': self.ingest_log(file)
                        else:
                            stat = file.stat()
                            old = self.db.execute('SELECT size,mtime_ns FROM artifact_sources WHERE path=? ORDER BY imported_at DESC LIMIT 1',
                                                  (normalized(file),)).fetchone()
                            if not old or tuple(old) != (stat.st_size, stat.st_mtime_ns): self.ingest_artifact(file)
                    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
                        self.problem(normalized(file), exc)
                with self.db: self.clear_problem(str(path))
            except (OSError, ValueError) as exc:
                self.problem(str(path), exc)
        self.ingest_journal()
        # Notes may precede their recording or arrive while a log is still growing.
        with self.db:
            for note in self.db.execute('SELECT id,recording_ref,recording_id,occurred_at FROM annotations WHERE sample_id IS NULL AND recording_ref IS NOT NULL').fetchall():
                recording = note['recording_id'] or self.find_recording(note['recording_ref'])
                if not recording: continue
                sample = self.db.execute('SELECT id FROM samples WHERE recording_id=? AND timestamp=? LIMIT 1',
                                         (recording,note['occurred_at'])).fetchone()
                if recording==note['recording_id'] and sample is None:continue
                self.db.execute('UPDATE annotations SET recording_id=?,sample_id=? WHERE id=?',
                                (recording, sample[0] if sample else None, note['id']))
        self.review_stop_observations()

    def stats(self):
        def count(table): return self.db.execute('SELECT count(*) FROM '+table).fetchone()[0]
        result = {key:count(key) for key in ('recordings','sources','samples','annotations','artifacts','import_errors','problems')}
        result['aldl_frames'] = self.db.execute("SELECT count(*) FROM samples WHERE record_type='aldl_frame'").fetchone()[0]
        result['obd2_records'] = result['samples'] - result['aldl_frames']
        return result

    def review_stop_observations(self):
        # Preserve original annotations. Add a review alongside old automatic
        # entries so a key-off's stale RPM followed by a restart is not another
        # stall. New observations use the same rule at ingestion.
        notes=self.db.execute("SELECT a.id,s.* FROM annotations a JOIN samples s ON s.id=a.sample_id LEFT JOIN event_classifications c ON c.annotation_id=a.id WHERE a.origin='automatic_observation' AND a.kind='engine_stop_candidate' AND c.annotation_id IS NULL").fetchall()
        with self.db:
            for note in notes:
                previous=self.db.execute('SELECT * FROM samples WHERE recording_id=? AND line_number<? ORDER BY line_number DESC LIMIT 1',(note['recording_id'],note['line_number'])).fetchone()
                if previous is None:continue
                kind,title,confidence=stop_observation(dict(note),dict(previous))
                evidence=packed(dict(previous_timestamp=previous['timestamp'],previous_voltage=previous['battery_voltage'],gap_seconds=note['gap_seconds'],rule='Power-up or gap is not a newly observed powered engine stop'))
                self.db.execute('INSERT INTO event_classifications VALUES(?,?,?,?,?,?,?)',(note['id'],kind,title,confidence,evidence,1,utc_now()))


class ArchiveService:
    """Background catch-up, live tailing, retry and a separate durable note journal."""
    def __init__(self, path=None, log_roots=(), interval=2):
        self.path = Path(path or default_path())
        self.log_roots = tuple(log_roots)
        self.interval = interval
        self.done = threading.Event()
        self._stop = threading.Event()
        self._wake = threading.Event()
        self._lock = threading.Lock()
        self._journal_lock = threading.Lock()
        self._status = dict(path=str(self.path), state='Starting database', error='', updated_at=None)
        from .forward import ForwardService
        self.forward=ForwardService(self.path)
        self._thread = threading.Thread(target=self._run, name='OBD1and2 database importer', daemon=True)
        self._thread.start()

    def status(self):
        with self._lock: return dict(self._status)

    def rescan(self):
        self._wake.set()
        self.forward.rescan()

    def request_close(self):
        self._stop.set()
        self._wake.set()

    def close(self, timeout=10):
        self.request_close()
        return self.done.wait(timeout)

    def _run(self):
        store = None
        try:
            while True:
                try:
                    if store is None:
                        store = ArchiveStore(self.path)
                        for root in self.log_roots:
                            store.add_root(root, recursive=False, required=False)
                    store.scan()
                    stats = store.stats()
                    state = dict(path=str(self.path), state=('Database updated with import warnings' if stats['problems'] or stats['import_errors'] else 'Database up to date'), error='',
                                 updated_at=utc_now(), **stats)
                    with self._lock: self._status = state
                except Exception as exc:
                    with self._lock:
                        self._status.update(state='Database unavailable; raw logging continues', error=str(exc))
                    if store:
                        store.close()
                        store = None
                if self._stop.is_set(): break
                self._wake.wait(self.interval)
                self._wake.clear()
        finally:
            if store: store.close()
            self.forward.close(timeout=15)
            self.done.set()

    def queue_note(self, body, *, kind='Note', occurred_at=None, recording_path=None):
        body = body.strip()
        if not body: raise ValueError('Enter a note first')
        if kind not in ('Note','Stall','Hesitation','Key off','Steering load'):
            raise ValueError('Unknown annotation kind')
        if occurred_at:
            try:occurred_at = datetime.fromisoformat(occurred_at.replace('Z','+00:00')).isoformat(timespec='milliseconds')
            except ValueError:raise ValueError('Use YYYY-MM-DD HH:MM:SS for the event time, or tap Use latest sample time') from None
        note = dict(id=str(uuid.uuid4()), kind=kind, body=body, occurred_at=occurred_at,
                    recording_path=str(recording_path) if recording_path else None, created_at=utc_now())
        # Separate append-only journal makes notes recoverable even if SQLite fails.
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._journal_lock, (self.path.parent/'annotations.jsonl').open('a+b', buffering=0) as f:
            f.seek(0,2)
            if f.tell():
                f.seek(-1,2)
                if f.read(1)!=b'\n':
                    f.seek(0,2)
                    if f.write(b'\n')!=1:raise OSError('Could not isolate incomplete journal tail')
            payload = (packed(note)+'\n').encode('utf-8')
            view=memoryview(payload)
            while view:
                written=f.write(view)
                if not written:raise OSError('Annotation journal write incomplete')
                view=view[written:]
            os.fsync(f.fileno())
        self.rescan()
        return note['id']

    def read(self, sql, parameters=()):
        # A short read-only connection never creates or repairs a missing database.
        with closing(sqlite3.connect(self.path.resolve().as_uri()+'?mode=ro', uri=True, timeout=.1)) as db:
            db.row_factory = sqlite3.Row
            return [dict(r) for r in db.execute(sql, parameters)]

    def recent_annotations(self, limit=100):
        return self.read("SELECT a.*,(SELECT path FROM artifact_sources WHERE artifact_id=a.artifact_id LIMIT 1) AS document_path FROM reviewed_events a ORDER BY CASE a.origin WHEN 'user' THEN 0 ELSE 1 END,coalesce(a.occurred_at,a.created_at) DESC LIMIT ?", (limit,))

    def latest_sample(self, path=None):
        if path:
            result = self.read('SELECT p.timestamp,r.name,s.path FROM sources s JOIN recordings r ON r.id=s.recording_id JOIN samples p ON p.recording_id=r.id WHERE s.path=? ORDER BY s.generation DESC,p.line_number DESC LIMIT 1', (normalized(path),))
            if result: return result[0]
        protocol=('obd2' if Path(path).name.startswith('OBD2_') else 'aldl') if path else None
        result = self.read('SELECT p.timestamp,r.name,(SELECT path FROM sources WHERE recording_id=r.id ORDER BY generation DESC LIMIT 1) AS path FROM samples p JOIN recordings r ON r.id=p.recording_id WHERE (? IS NULL OR r.protocol=?) AND p.timestamp IS NOT NULL ORDER BY p.timestamp DESC LIMIT 1',(protocol,protocol))
        return result[0] if result else None


def main(argv=None):
    parser = argparse.ArgumentParser(description='Additive OBD1and2 annotated database import; sources are read-only')
    parser.add_argument('--database', type=Path, default=default_path())
    parser.add_argument('--logs', type=Path, action='append', default=[])
    parser.add_argument('--annotations', type=Path, action='append', default=[])
    parser.add_argument('--report', type=Path)
    args = parser.parse_args(argv)
    store = ArchiveStore(args.database)
    try:
        for path in args.logs: store.add_root(path, 'logs')
        for path in args.annotations: store.add_root(path, 'annotations')
        store.scan()
        result = dict(database=str(args.database), **store.stats())
        result['problems_detail'] = [dict(row) for row in store.db.execute('SELECT * FROM problems')]
        result['integrity_check'] = store.db.execute('PRAGMA integrity_check').fetchone()[0]
        if args.report: args.report.write_text(json.dumps(result,indent=2), encoding='utf-8')
        print(json.dumps(result,indent=2))
        return result
    finally: store.close()


if __name__ == '__main__': main()
