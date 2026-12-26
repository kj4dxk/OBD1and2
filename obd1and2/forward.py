"""Durable local store-and-forward; SMB calls never run in acquisition/indexing.

The spool contains immutable byte snapshots. A separate daemon publishes verified
temporary files, then renames them. Local raw files are only ever read.
"""
from __future__ import annotations
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sqlite3
import threading
import time
import uuid

_sender_locks={}
_sender_locks_guard=threading.Lock()


def sha(data):return hashlib.sha256(data).hexdigest()


def file_hash(path):
    value=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):value.update(block)
    return value.hexdigest()


class ForwardQueue:
    def __init__(self,folder):
        self.folder=Path(folder);self.folder.mkdir(parents=True,exist_ok=True)
        self.spool=self.folder/'outbox';self.spool.mkdir(exist_ok=True)
        self.db=sqlite3.connect(self.folder/'forward-queue.sqlite3',timeout=1)
        try:
            self.db.row_factory=sqlite3.Row
            self.db.execute('PRAGMA journal_mode=WAL');self.db.execute('PRAGMA synchronous=FULL')
            self.db.executescript('''
          CREATE TABLE IF NOT EXISTS jobs(relative_path TEXT PRIMARY KEY, blob_hash TEXT NOT NULL,
            size INTEGER NOT NULL, source_path TEXT, last_hash TEXT, last_destination TEXT,
            inflight_hash TEXT, published_path TEXT, last_error TEXT, synced_at REAL);
          CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY,size INTEGER,mtime_ns INTEGER,
            relative_path TEXT,blob_hash TEXT);
          CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT);
            ''')
            self.db.commit()
        except BaseException:
            self.db.close()
            raise

    def close(self):self.db.close()

    def blob(self,data):
        value=sha(data);path=self.spool/(value+'.blob')
        if not path.exists() or path.stat().st_size!=len(data) or file_hash(path)!=value:
            temporary=self.spool/(uuid.uuid4().hex+'.tmp')
            try:
                with temporary.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
                os.replace(temporary,path)
            finally:
                if temporary.exists():temporary.unlink()
        return value

    def put(self,relative,data,source=None):
        value=self.blob(data)
        with self.db:
            self.db.execute('''INSERT INTO jobs(relative_path,blob_hash,size,source_path)
              VALUES(?,?,?,?) ON CONFLICT(relative_path) DO UPDATE SET
              blob_hash=excluded.blob_hash,size=excluded.size,source_path=excluded.source_path''',
              (relative,value,len(data),str(source) if source else None))
        return value

    def stage_file(self,path,relative):
        path=Path(path);stat=path.stat();key=os.path.normcase(str(path.resolve()))
        previous=self.db.execute('SELECT * FROM files WHERE path=?',(key,)).fetchone()
        if previous and previous['size']==stat.st_size and previous['mtime_ns']==stat.st_mtime_ns:
            return
        with path.open('rb') as f:data=f.read(stat.st_size)
        # A replacement is retained as another raw generation, never silently
        # substituted for an older non-prefix capture in the outbox or NAS.
        if previous:
            relative=previous['relative_path']
            if len(data)<previous['size'] or sha(data[:previous['size']])!=previous['blob_hash']:
                parts=PurePosixPath(relative)
                relative=str(parts.parent/'revisions'/sha(data)[:16]/path.name)
        value=self.put(relative,data,path)
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO files VALUES(?,?,?,?,?)',
                            (key,len(data),stat.st_mtime_ns,relative,value))

    def pending(self,destination):
        return self.db.execute('SELECT * FROM jobs WHERE last_hash IS NULL OR last_hash!=blob_hash OR last_destination IS NULL OR last_destination!=? ORDER BY relative_path',
                               (destination,)).fetchall()

    def cleanup(self):
        keep={r[0] for r in self.db.execute('SELECT blob_hash FROM jobs UNION SELECT inflight_hash FROM jobs WHERE inflight_hash IS NOT NULL')}
        for path in self.spool.glob('*.blob'):
            if path.stem not in keep:
                try:path.unlink()
                except OSError:pass


def publish_blob(blob, destination, relative, expected_hash, previous_hash=None):
    """Return published path and conflict status; never touch a local raw log."""
    parts=PurePosixPath(relative)
    if parts.is_absolute() or any(p in ('.','..') or ':' in p or '\\' in p for p in parts.parts):
        raise ValueError('Unsafe forwarding path')
    if file_hash(blob)!=expected_hash:raise ValueError('Local outbox checksum failed; restaging')
    target=Path(destination).joinpath(*parts.parts)
    target.parent.mkdir(parents=True,exist_ok=True)
    conflict=False
    if target.exists():
        remote_hash=file_hash(target)
        if remote_hash==expected_hash:return str(target),False
        owned=previous_hash is not None and remote_hash==previous_hash
        if not owned and relative.startswith('raw/'):
            # Advancing an exact raw-file prefix does not discard existing bytes.
            with target.open('rb') as f:remote=f.read()
            with Path(blob).open('rb') as f:owned=f.read(len(remote))==remote
        if not owned:
            target=target.with_name(target.stem+'.conflict-'+expected_hash[:16]+target.suffix)
            conflict=True
            if target.exists() and file_hash(target)==expected_hash:return str(target),True
    temporary=target.with_name('.'+target.name+'.'+uuid.uuid4().hex+'.part')
    try:
        with Path(blob).open('rb') as src,temporary.open('xb') as out:
            shutil.copyfileobj(src,out,1024*1024);out.flush();os.fsync(out.fileno())
        if file_hash(temporary)!=expected_hash:raise OSError('Forwarded file verification failed')
        os.replace(temporary,target)
    finally:
        try:
            if temporary.exists():temporary.unlink()
        except OSError:pass
    return str(target),conflict


class ForwardService:
    def __init__(self,database,interval=5,retry_seconds=15,database_interval=60):
        self.database=Path(database);self.folder=self.database.parent
        self.config_path=self.folder/'sync.json'
        self.interval=interval;self.retry_seconds=retry_seconds;self.database_interval=database_interval
        self._stop=threading.Event();self._stage_wake=threading.Event();self._send_wake=threading.Event()
        self._force=threading.Event();self.done=threading.Event();self.sender_done=threading.Event()
        self._lock=threading.Lock()
        # A protocol switch can create a new service while an old SMB call is
        # still blocked. Keep a single sender for this folder in this process.
        with _sender_locks_guard:
            self._sender_lock=_sender_locks.setdefault(os.path.normcase(str(self.folder.resolve())),threading.Lock())
        self._status=dict(state='Sync disabled',pending=0,pending_bytes=0,error='',spool_error='',last_success=None,conflicts=0)
        self._stage_thread=threading.Thread(target=self._stage_loop,name='OBD1and2 local forwarding spool',daemon=True)
        self._send_thread=threading.Thread(target=self._send_loop,name='OBD1and2 Synology sender',daemon=True)
        self._stage_thread.start();self._send_thread.start()

    def configuration(self):
        try:
            data=json.loads(self.config_path.read_text(encoding='utf-8-sig'))
            if not isinstance(data,dict):raise ValueError('Invalid sync configuration')
            if not isinstance(data.get('enabled'),bool):raise ValueError('Invalid sync enabled setting')
            if not isinstance(data.get('destination'),str):raise ValueError('Invalid sync destination')
            if data['enabled'] and not Path(data['destination']).is_absolute():raise ValueError('Sync destination must be an absolute folder path')
            return data
        except FileNotFoundError:return dict(enabled=False,destination='')

    def configure(self,destination,enabled=True):
        destination=str(destination).strip()
        if enabled and (not destination or not Path(destination).is_absolute()):
            raise ValueError('Enter an absolute Synology/network folder path')
        # This writes only local settings; validating/saving never contacts SMB.
        self.folder.mkdir(parents=True,exist_ok=True)
        temporary=self.folder/('sync-'+uuid.uuid4().hex+'.tmp')
        try:
            with temporary.open('x',encoding='utf-8') as f:
                json.dump(dict(enabled=bool(enabled),destination=destination),f,indent=2)
                f.flush();os.fsync(f.fileno())
            os.replace(temporary,self.config_path)
        finally:
            if temporary.exists():temporary.unlink()
        self.rescan()

    def status(self):
        with self._lock:return dict(self._status)

    def update(self,**values):
        with self._lock:self._status.update(values)

    def rescan(self):
        self._force.set();self._stage_wake.set();self._send_wake.set()

    def request_close(self):
        self._stop.set();self._stage_wake.set();self._send_wake.set()

    def close(self,timeout=10):
        self.request_close()
        # SMB can block inside Windows. Do not hold the UI/raw logger open for it.
        # The durable job remains pending and the remote final file is atomic.
        return self.done.wait(timeout)

    def _stage(self,queue,force=False):
        base=self.folder.parent
        errors=[]
        paths=set((base/'OBD1and2-ALDL').glob('*_LOG.txt'))|set(base.glob('OBD2_*_LOG.jsonl'))
        truck_logs=base/'OBD1and2-ALDL'/'1227747'/'logs'
        paths.update(truck_logs.glob('*_LOG.txt'))
        paths.update(Path(r[0]) for r in queue.db.execute('SELECT path FROM files')
                     if r[0].endswith('_LOG.txt') or r[0].endswith('_LOG.jsonl'))
        try:
            if self.database.exists():
                with closing(sqlite3.connect(self.database.resolve().as_uri()+'?mode=ro',uri=True,timeout=1)) as source:
                    paths.update(Path(r[0]) for r in source.execute('SELECT DISTINCT path FROM sources'))
        except sqlite3.Error as exc:errors.append('Database source list unavailable; local raw folders still forwarded: '+str(exc))
        for path in paths:
            if str(path).startswith('\\\\'):continue
            try:
                if path.parent==base/'OBD1and2-ALDL':relative='raw/ALDL/'+path.name
                elif path.parent==truck_logs:relative='raw/ALDL/1227747/'+path.name
                elif path.parent==base and path.name.startswith('OBD2_'):relative='raw/OBD-II/'+path.name
                else:relative='raw/imported/'+sha(str(path.parent).encode())[:12]+'/'+path.name
                queue.stage_file(path,relative)
                metadata=path.with_suffix('.meta.toml')
                if metadata.exists():queue.stage_file(metadata,str(PurePosixPath(relative).with_suffix('.meta.toml')))
            except OSError as exc:errors.append('A local source is unavailable: '+str(exc))
        try:self._stage_database(queue,force)
        except (OSError,sqlite3.Error,ValueError) as exc:
            errors.append('Database snapshot unavailable; raw files remain queued: '+str(exc))
        journal=self.folder/'annotations.jsonl'
        if journal.exists():queue.stage_file(journal,'database/annotations.jsonl')
        manifest=[dict(r) for r in queue.db.execute('SELECT relative_path,source_path,blob_hash,size FROM jobs ORDER BY relative_path')
                  if r['relative_path']!='manifest.json']
        queue.put('manifest.json',(json.dumps(dict(format_version=1,files=manifest),indent=2)+'\n').encode('utf-8'))
        queue.cleanup()
        self.update(spool_error='\n'.join(errors))

    def _stage_database(self,queue,force=False):
        if not self.database.exists():return
        with closing(sqlite3.connect(self.database.resolve().as_uri()+'?mode=ro',uri=True,timeout=1)) as source:
            signature=str((source.execute('SELECT count(*),max(id) FROM samples').fetchone(),
                           source.execute('SELECT count(*),max(created_at) FROM annotations').fetchone(),
                           source.execute('SELECT count(*) FROM artifacts').fetchone(),
                           source.execute('SELECT count(*) FROM event_classifications').fetchone(),
                           source.execute('SELECT max(updated_at) FROM sources').fetchone()))
            old=queue.db.execute("SELECT value FROM meta WHERE key='snapshot_signature'").fetchone()
            when=queue.db.execute("SELECT value FROM meta WHERE key='snapshot_time'").fetchone()
            elapsed=time.time()-float(when[0]) if when else float('inf')
            if force or (not old or old[0]!=signature) and elapsed>=self.database_interval:
                temporary=queue.spool/(uuid.uuid4().hex+'.sqlite3')
                try:
                    with closing(sqlite3.connect(temporary)) as backup:
                        source.backup(backup)
                        backup.execute('PRAGMA journal_mode=DELETE')
                        backup.commit()
                        if backup.execute('PRAGMA quick_check').fetchone()[0]!='ok':raise ValueError('Database snapshot integrity check failed')
                    queue.put('database/diagnostics.sqlite3',temporary.read_bytes(),self.database)
                    with queue.db:
                        queue.db.execute('INSERT OR REPLACE INTO meta VALUES(?,?)',('snapshot_signature',signature))
                        queue.db.execute('INSERT OR REPLACE INTO meta VALUES(?,?)',('snapshot_time',str(time.time())))
                finally:
                    if temporary.exists():temporary.unlink()

    def _stage_loop(self):
        queue=None
        try:
            while True:
                try:
                    cfg=self.configuration()
                    if cfg['enabled']:
                        if queue is None:queue=ForwardQueue(self.folder)
                        force=self._force.is_set() or self._stop.is_set()
                        self._force.clear()
                        self._stage(queue,force)
                        pending=queue.pending(cfg['destination'])
                        self.update(pending=len(pending),pending_bytes=sum(r['size'] for r in pending),destination=cfg['destination'])
                        self._send_wake.set()
                    else:self.update(state='Sync paused' if cfg['destination'] else 'Sync disabled')
                except Exception as exc:self.update(state='Local forwarding spool needs attention',error=str(exc))
                if self._stop.is_set():break
                self._stage_wake.wait(self.interval);self._stage_wake.clear()
        finally:
            if queue:queue.close()
            self.done.set()

    def _send_loop(self):
        queue=None;retry_at=0;acquired=False
        try:
            while not self._stop.is_set():
                if self._sender_lock.acquire(timeout=.1):acquired=True;break
            while not self._stop.is_set():
                try:
                    cfg=self.configuration()
                    if not cfg['enabled']:
                        self._send_wake.wait(1);self._send_wake.clear();continue
                    if time.monotonic()<retry_at:
                        self._send_wake.wait(min(1,retry_at-time.monotonic()));self._send_wake.clear();continue
                    if queue is None:queue=ForwardQueue(self.folder)
                    pending=queue.pending(cfg['destination'])
                    if not pending:
                        self.update(state='Stored data forwarded' if self.status()['last_success'] else 'Nothing new queued for forwarding',pending=0,pending_bytes=0)
                        self._send_wake.wait(1);self._send_wake.clear();continue
                    self.update(state='Forwarding stored data to Synology',pending=len(pending))
                    for job in pending:
                        if self._stop.is_set():break
                        current_cfg=self.configuration()
                        if not current_cfg['enabled'] or current_cfg['destination']!=cfg['destination']:break
                        # Claim the current snapshot in one transaction. A local
                        # append may have superseded the pending-list snapshot.
                        with queue.db:
                            queue.db.execute('BEGIN IMMEDIATE')
                            job=queue.db.execute('SELECT * FROM jobs WHERE relative_path=?',(job['relative_path'],)).fetchone()
                            value=job['blob_hash']
                            queue.db.execute('UPDATE jobs SET inflight_hash=? WHERE relative_path=?',(value,job['relative_path']))
                        try:
                            published,conflict=publish_blob(queue.spool/(value+'.blob'),cfg['destination'],job['relative_path'],value,
                                job['last_hash'] if job['last_destination']==cfg['destination'] else None)
                            with queue.db:
                                queue.db.execute('UPDATE jobs SET last_hash=?,last_destination=?,inflight_hash=NULL,published_path=?,last_error=NULL,synced_at=? WHERE relative_path=?',
                                    (value,cfg['destination'],published,time.time(),job['relative_path']))
                            status=self.status()
                            self.update(last_success=time.time(),error='',conflicts=status['conflicts']+int(conflict))
                        except Exception:
                            with queue.db:
                                queue.db.execute('UPDATE jobs SET inflight_hash=NULL,last_error=? WHERE relative_path=?',('Forward failed; retained locally',job['relative_path']))
                                queue.db.execute('UPDATE files SET mtime_ns=-1 WHERE blob_hash=?',(value,))
                            raise
                except Exception as exc:
                    self.update(state='Synology unavailable; data queued locally',error=str(exc))
                    retry_at=time.monotonic()+self.retry_seconds
                self._send_wake.wait(.2);self._send_wake.clear()
        finally:
            if queue:queue.close()
            if acquired:self._sender_lock.release()
            self.sender_done.set()
