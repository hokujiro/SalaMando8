"""Planificador local. Una transacción guarda el paso, sus eventos y el próximo trabajo."""
import hashlib
import json
import sqlite3
import threading
import time
from pathlib import Path
from motor import Run
from memoria import MemoryStore
from consumo import Spending
from workspaces import WorkspaceStore, review_changes


def database_path(base, port):
    folder = Path(base)/'.sala'
    folder.mkdir(mode=0o700, exist_ok=True)
    return folder/('encargos-'+str(port)+'.sqlite3')


class Conflict(Exception):
    pass


class Scheduler:
    def __init__(self, path):
        self.cv = threading.Condition()
        self.closing = self.closed = self.fault = False
        self.active = {}
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript("""
            PRAGMA journal_mode=WAL;
            PRAGMA synchronous=FULL;
            CREATE TABLE IF NOT EXISTS runs (
                key TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, payload TEXT,
                checkpoint TEXT NOT NULL, summary TEXT NOT NULL, updated INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS events (
                run TEXT NOT NULL, seq INTEGER NOT NULL, event TEXT NOT NULL,
                PRIMARY KEY (run, seq)
            );
        """)
        self.workspaces = WorkspaceStore(self.db, Path(path).with_suffix('.trabajo'))
        self.memory = MemoryStore(self.db)
        self.spending = Spending(self.db)
        for key, data, checkpoint in self.db.execute(
                'SELECT key,payload,checkpoint FROM runs WHERE payload IS NOT NULL').fetchall():
            run = Run(json.loads(data), json.loads(checkpoint), self.events(key))
            run.memory_store = self.memory
            run.rates = self.spending.rates(run.data.get("projectKey"))
            self.workspaces.bind(key,run)
            self.active[key] = run
            before = len(run.events)
            run.recover()
            self.save(key, run, before)
        self.threads = [threading.Thread(target=self.worker, daemon=True) for _ in range(4)]
        for t in self.threads:
            t.start()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        with self.cv:
            self.closing = True
            for run in self.active.values():
                run.stop.set()  # No equivale a la cancelación persistente del usuario.
            self.cv.notify_all()
        for t in self.threads:
            t.join(timeout=2)
        with self.cv:
            self.closed = True
            self.db.close()

    def events(self, key, after=0):
        return [json.loads(row[0]) for row in self.db.execute(
            'SELECT event FROM events WHERE run=? AND seq>=? ORDER BY seq', (key,after))]

    def snapshot(self, key, after=0):
        with self.cv:
            row = self.db.execute('SELECT summary FROM runs WHERE key=?', (key,)).fetchone()
            if row:
                return dict(json.loads(row[0]), events=self.events(key, after))

    def fail_closed(self):
        self.fault = True
        for run in self.active.values():
            run.stop.set()
        self.cv.notify_all()
        print('Sala ha suspendido los encargos. Comprueba el espacio y reinicia el servidor.', flush=True)

    def save(self, key, run, before, creation=None, artifact=None):
        # Los perfiles y las instrucciones de entrada solo se necesitan mientras haya trabajo.
        try:
            with self.db:
                if creation:
                    self.db.execute("INSERT INTO runs VALUES (?,?,?,'{}','{}',0)", (key,*creation))
                    self.workspaces.register(key,run)
                    self.memory.register(key,run)
                if run.done:
                    self.memory.finish(key,run)
                self.spending.save(key,run,before,creation)
                if artifact:
                    self.db.execute('INSERT OR REPLACE INTO artifacts VALUES (?,?,?,?,?)',(key,*artifact))
                self.db.executemany('INSERT INTO events VALUES (?,?,?)',
                    ((key, seq, json.dumps(run.events[seq])) for seq in range(before,len(run.events))))
                self.db.execute('''UPDATE runs SET checkpoint=?,summary=?,updated=?,
                                payload=CASE WHEN ? THEN NULL ELSE payload END WHERE key=?''',
                                (json.dumps({} if run.done else run.state), json.dumps(run.summary()),
                                 int(time.time()), run.done, key))
        except sqlite3.Error:
            self.fail_closed()
            raise
        if run.done:
            self.active.pop(key, None)
            if run.workspace:
                run.workspace.retire()

    def check(self):
        if self.closing or self.fault:
            raise Conflict('Planificador suspendido. Comprueba el almacenamiento y reinicia Sala.')

    def submit(self, key, run):
        payload = json.dumps(run.data, sort_keys=True)
        fingerprint = hashlib.sha256(payload.encode()).hexdigest()
        with self.cv:
            self.check()
            row = self.db.execute('SELECT fingerprint FROM runs WHERE key=?', (key,)).fetchone()
            if row:
                if row[0] != fingerprint:
                    raise Conflict('Ya existe otro encargo con este identificador.')
                return
            if len(self.active) >= 4:
                raise Conflict('Hay cuatro encargos abiertos. Finaliza uno antes de iniciar otro.')
            project = run.data.get('projectKey')
            if project and self.spending.has_task(project,key):
                raise Conflict('Ya existe una consulta con este identificador.')
            if project and any(r.data.get('projectKey') == project and r.members.keys() & run.members.keys()
                               for r in self.active.values()):
                raise Conflict('Un agente de este equipo ya tiene un encargo pendiente.')
            self.workspaces.bind(key,run)
            run.memory_store = self.memory
            run.rates = self.spending.rates(run.data.get("projectKey"))
            self.save(key, run, 0, (fingerprint, payload))
            self.active[key] = run
            self.cv.notify_all()

    def memories(self,data):
        with self.cv,self.db:
            self.check()
            return self.memory.handle(data)

    def spend(self,data):
        with self.cv,self.db:
            self.check()
            return self.spending.handle(data)

    def quick(self,tracking,provider,model,invoke):
        args=(tracking['project'],tracking['key'],tracking['agent'],provider,model)
        with self.cv,self.db:
            self.check()
            reason=self.spending.begin_quick(*args)
            if reason:
                raise Conflict(reason)
        result=None
        try:
            result=invoke()
            return result
        finally:
            with self.cv:
                if not self.closed:
                    with self.db:
                        self.spending.end_quick(*args,result)

    def configure(self, data):
        with self.cv:
            self.check()
            project = data['project']
            if 'root' not in data:
                return self.workspaces.get(project)
            if any(r.workspace and r.data['projectKey']==project for r in self.active.values()):
                raise Conflict('Hay encargos que usan esta carpeta. Termínalos o detenlos para editar permisos.')
            return self.workspaces.set(project, data)

    def changes(self,data,apply):
        with self.cv:
            self.check()
            order=self.workspaces.delivery(data)
            if apply:
                return review_changes(order,data,True)
        return review_changes(order,data)

    def control(self, key, action, data=None):
        with self.cv:
            self.check()
            run = self.active.get(key)
            if not run:
                return
            before = len(run.events)
            if action == '/guide':
                if 'iniciativa' not in run.data:raise Conflict('Encargo no compatible.')
                run.state.setdefault('guidance',[]).append(data)
            elif action == '/loop':
                if not run.flow:
                    raise Conflict('Este encargo no tiene loops.')
                try:
                    run.flow.loops.resolve(run,data)
                except ValueError:
                    raise Conflict('Decisión no válida o vuelta ya resuelta. Actualiza el seguimiento.')
            elif action == '/stop':
                run.cancel()
            else:
                hold=run.state.get('budgetHold')
                if action=='/resume' and hold:
                    reason=self.spending.guard(run.data.get('projectKey'),key,hold['actor'])
                    if reason:
                        raise Conflict(reason)
                run.pause(action == '/pause')
            self.save(key, run, before)
            self.cv.notify_all()

    def pick(self):
        # Rotar encargos. Un responsable en espera no ocupa una de las cuatro plazas.
        while True:
            changed = False
            for key, run in list(self.active.items()):
                before = len(run.events)
                call = run.claim(lambda actor:self.spending.guard(run.data.get('projectKey'),key,actor))
                if len(run.events) != before:
                    self.save(key, run, before)
                    changed = True
                if call:
                    self.active[key] = self.active.pop(key)
                    return key, run, call
            if not changed:
                return None
            self.cv.notify_all()

    def worker(self):
        while True:
            with self.cv:
                while not self.closing and not self.fault:
                    try:
                        job = self.pick()
                    except Exception:
                        if not self.fault:
                            self.fail_closed()
                        return
                    if job:
                        break
                    self.cv.wait()
                else:
                    return
            key, run, (i, context) = job
            if run.stop.is_set():
                continue
            result, error = run.execute(i, context)
            with self.cv:
                if self.closed or self.fault or run.done:
                    continue
                # Conservar una respuesta que llegó a tiempo durante un cierre normal.
                if self.closing and error:
                    continue
                before = len(run.events)
                try:
                    artifact=result.pop('_artifact',None) if result and 'operation' in context else None
                    run.finish(i, result, error)
                    self.save(key, run, before, artifact=artifact)
                except Exception:
                    if not self.fault:
                        self.fail_closed()
                    return
                self.cv.notify_all()
