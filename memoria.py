"""Memoria local por proyecto. El servidor selecciona los textos que recibe cada agente."""
import json
import re
import time
import unicodedata
from workspaces import project_id

KINDS = ('aprendizaje','decision','tecnologia','limitacion','resumen')
MODES = ('team','private','off')
# Hasta tres fragmentos además del relevo de la tarea anterior.
FRAGMENTS = 3
EXCERPT = 600
IGNORE = set(('a al algo anterior aqui asi cada como con cual cuando da de del desde donde durante e el ella '
              'en entre es esta estas este estos esto favor fue ha hacer hasta hay informe la las le lo los mas '
              'me mi mis muy necesito nos o otra otro para paso por proyecto que quiero revisa se sin sobre son '
              'su sus tarea te tengo todo tu tus un una unas uno unos usa ver y ya the of for and to').split())


def normalize(text):
    return ''.join(c for c in unicodedata.normalize('NFKD',text.casefold()) if not unicodedata.combining(c))


def terms(text):
    plain=normalize(text)
    result = {}
    for word in re.findall(r'[^\W_]+',plain):
        if word in IGNORE or len(word)<2:
            continue
        if word.endswith(('as','os')) and len(word)>4:
            word=word[:-1]
        result[word[:60]]=None
    return list(result)


def fragment(body,tokens):
    if len(body)<=EXCERPT:
        return body
    # Centrar el fragmento en la zona con más términos distintos, aunque esté al final de la nota.
    plain=normalize(body)
    positions=[(pos,token) for token in tokens if (pos:=plain.find(token))>=0]
    if not positions:
        return body[:EXCERPT-1]+'…'
    anchor=max(sorted(positions),key=lambda p:sum(p[0]<=n<p[0]+EXCERPT-100 for n,_ in positions))[0]
    start=max(0,min(anchor-80,len(body)-EXCERPT+1))
    if 0<start<len(body)-EXCERPT:
        space=body.find(' ',start,start+60)
        if space>=0:
            start=space+1
    left='…' if start else ''
    text=left+body[start:]
    return text if len(text)<=EXCERPT else text[:EXCERPT-1]+'…'


def clean(value, size):
    if type(value) is not str or len(value)>size or '\0' in value:
        raise ValueError()
    value.encode('utf8')
    return value.strip()


def integer(n, low=1):
    if type(n) is not int or n<low or n>2**63-1:
        raise ValueError()
    return n


def learnings(obj, mode):
    """El modelo solo propone notas nuevas. Nunca elige proyecto, dueño, prioridad ni identificador."""
    items=obj.get('aprendizajes')
    if mode not in ('private','team') or type(items) is not list:
        return []
    out=[]
    for raw in items[:2]:
        if type(raw) is not dict:
            continue
        try:
            title=clean(raw.get('titulo',''),90)
            body=clean(raw.get('texto'),500)
        except ValueError:
            continue
        kind=raw.get('tipo','aprendizaje')
        if body and kind in KINDS[:-1]:
            out.append(dict(title=title,body=body,kind=kind,
                            shared=mode=='team' and raw.get('compartir') is True))
    return out


class MemoryConflict(Exception):
    pass


class MemoryStore:
    def __init__(self,db):
        self.db=db
        db.executescript('''
            CREATE TABLE IF NOT EXISTS memory_runs (
                run TEXT PRIMARY KEY, project TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT NOT NULL,
                owner INTEGER NOT NULL, kind TEXT NOT NULL, title TEXT NOT NULL, body TEXT NOT NULL,
                shared INTEGER NOT NULL, pinned INTEGER DEFAULT 0, archived INTEGER DEFAULT 0,
                run TEXT, seq INTEGER, created INTEGER NOT NULL, version INTEGER DEFAULT 1
            );
            CREATE INDEX IF NOT EXISTS memory_project ON memories(project,archived,created DESC);
            CREATE INDEX IF NOT EXISTS memory_handoff ON memories(project,owner,kind,archived,created DESC);
            CREATE TABLE IF NOT EXISTS memory_terms (
                project TEXT NOT NULL, term TEXT NOT NULL, note INTEGER NOT NULL, weight INTEGER NOT NULL,
                PRIMARY KEY(project,term,note)
            ) WITHOUT ROWID;
            CREATE INDEX IF NOT EXISTS memory_term_note ON memory_terms(note);
        ''')

    def index(self, project, key, title, body):
        weights={t:1 for t in terms(body)}
        weights.update({t:3 for t in terms(title)})
        self.db.execute('DELETE FROM memory_terms WHERE note=?',(key,))
        self.db.executemany('INSERT INTO memory_terms VALUES(?,?,?,?)',
                            ((project,t,key,w) for t,w in weights.items()))

    def insert(self, project, owner, kind, title, body, shared, pinned=False, run=None, seq=None, created=None):
        cur=self.db.execute('''INSERT INTO memories(project,owner,kind,title,body,shared,pinned,run,seq,created)
                              VALUES(?,?,?,?,?,?,?,?,?,?)''',
                            (project,owner,kind,title,body,shared,pinned,run,seq,created or int(time.time()*1000)))
        self.index(project,cur.lastrowid,title,body)
        return cur.lastrowid

    def register(self, key, run):
        # También marca los encargos sin memoria para que nunca se importen como históricos.
        self.db.execute('INSERT INTO memory_runs VALUES(?,?)',(key,run.data.get('projectKey','')))

    def capture(self, project, key, events, drafts=None, run=None):
        # Una versión rechazada no debe volver a aparecer tras una corrección.
        final={}
        for seq,e in enumerate(events):
            if e['kind']=='report':
                if run and e.get('loop') and run.state['steps'][e['step']].get('result')!=seq:
                    continue
                final[e['agent'],e.get('step')]=seq
        saved=0
        for seq in sorted(final.values()):
            e=events[seq]
            owner=e['agent']
            summary=e.get('summary')
            if type(summary) is not str or not summary.strip() or type(owner) is not int or owner<=0:
                continue
            meta=dict(run=key,seq=seq,created=e['at'])
            summary=summary[:1500].encode('utf8','replace').decode().replace('\0',' ')
            ids=[self.insert(project,owner,'resumen','',summary,False,**meta)]
            shared=0
            for note in (drafts or {}).get(str(seq),[]):
                if self.db.execute('''SELECT 1 FROM memories WHERE project=? AND owner=? AND kind=?
                                    AND shared=? AND body=? LIMIT 1''',
                                   (project,owner,note['kind'],note['shared'],note['body'])).fetchone():
                    continue
                ids.append(self.insert(project,owner,**note,**meta))
                shared+=int(note['shared'])
            if run:
                step={'step':e['step']} if 'step' in e else {}
                run.emit('memorized',owner,ids=ids,shared=shared,**step)
            saved+=len(ids)
        return saved

    def finish(self, key, run):
        if run.memory_mode in ('private','team') and not run.failed and not run.state['stopped']:
            self.capture(run.data['projectKey'],key,run.events,run.state.get('memoryDrafts'),run)

    def import_history(self, project, keys):
        # En las versiones anteriores la relación proyecto-encargo solo existía en el navegador.
        if type(keys) is not list or len(keys)>80:
            raise ValueError()
        total=0
        for key in keys:
            if type(key) is not str or not re.fullmatch('[a-f0-9-]{36}',key):
                raise ValueError()
            row=self.db.execute('''SELECT summary FROM runs WHERE key=? AND payload IS NULL
                                AND NOT EXISTS(SELECT 1 FROM memory_runs WHERE run=?)''',(key,key)).fetchone()
            if not row:
                continue
            state=json.loads(row[0])
            self.db.execute('INSERT INTO memory_runs VALUES(?,?)',(key,project))
            if state.get('done') and not state.get('stopped') and not state.get('failed'):
                events=[json.loads(r[0]) for r in self.db.execute('SELECT event FROM events WHERE run=? ORDER BY seq',(key,))]
                total+=self.capture(project,key,events)
        return {'count':total}

    @staticmethod
    def matches(query):
        tokens=terms(query)[:32]
        if not tokens:
            return 'SELECT NULL note,0 score WHERE 0',[]
        sql=('SELECT note,sum(weight) AS score FROM memory_terms WHERE project=? AND term IN ('+
             ','.join('?'*len(tokens))+') GROUP BY note')
        return sql,tokens

    def recall(self,project,owner,mode,query,previous=True,explicit=False):
        if mode not in ('team','private'):
            return None,[]
        last=None
        if previous:
            last=self.db.execute('''SELECT id,body FROM memories WHERE project=? AND owner=?
                AND kind='resumen' AND archived=0 ORDER BY created DESC,id DESC LIMIT 1''',(project,owner)).fetchone()
        sql,tokens=self.matches(query)
        params=([project,*tokens] if tokens else [])+[project,owner,mode=='team',last[0] if last else -1,not explicit]
        rows=self.db.execute('''SELECT m.id,owner,kind,title,body,shared,created FROM memories m
            LEFT JOIN ('''+sql+''') t ON t.note=m.id
            WHERE m.project=? AND archived=0 AND (owner=? OR (shared=1 AND ?)) AND id!=?
            AND (t.score>0 OR (pinned=1 AND ?))
            ORDER BY pinned DESC, t.score DESC, created DESC, id DESC
            LIMIT 18''',params)
        notes=[]
        seen={fragment(last[1],tokens)} if last else set()
        for key,author,kind,title,body,shared,created in rows:
            excerpt=fragment(body,tokens)
            if excerpt in seen:
                continue
            seen.add(excerpt)
            item=dict(id=key,autor=author,tipo=kind,texto=excerpt,compartido=bool(shared),
                      fecha=time.strftime('%Y-%m-%d',time.localtime(created/1000)))
            if title:
                item['titulo']=title
            notes.append(item)
            if len(notes)>=FRAGMENTS:
                break
        return last,notes

    def listing(self,project,data):
        scope=data.get('scope','all')
        kind=data.get('kind','')
        query=clean(data.get('query',''),240)
        owner=data.get('owner')
        offset=integer(data.get('offset',0),0)
        if scope not in ('all','team','private','archived') or (kind and kind not in KINDS):
            raise ValueError()
        where=['m.project=?','archived=?']
        params=[project,scope=='archived']
        if scope in ('team','private'):
            where.append('shared=?')
            params.append(scope=='team')
        if kind:
            where.append('kind=?')
            params.append(kind)
        if owner is not None:
            where.append('owner=?')
            params.append(integer(owner,0))
        ids=data.get('ids')
        if ids is not None:
            if type(ids) is not list or not 1<=len(ids)<=8:
                raise ValueError()
            where=['m.project=?','m.id IN ('+','.join('?'*len(ids))+')']
            params=[project]+[integer(n) for n in ids]
        sql,tokens=self.matches(query)
        if query:
            where.append('(t.score>0 OR instr(lower(m.title||\' \'||m.body),lower(?))>0)')
            params.append(query)
        base=' FROM memories m LEFT JOIN ('+sql+') t ON t.note=m.id WHERE '+' AND '.join(where)
        params=([project,*tokens] if tokens else [])+params
        total=self.db.execute('SELECT count(*)'+base,params).fetchone()[0]
        cur=self.db.execute('SELECT id,owner,kind,title,body,shared,pinned,archived,run,seq,created,version'+base+
                            ' ORDER BY pinned DESC,t.score DESC,created DESC,id DESC LIMIT 30 OFFSET ?',params+[offset])
        return dict(total=total,items=[dict(zip([c[0] for c in cur.description],row)) for row in cur])

    def handle(self,data):
        project=project_id(data['project'])
        action=data['action']
        if action=='import':
            return self.import_history(project,data['keys'])
        if action=='list':
            return self.listing(project,data)
        if action=='preview':
            actors=data['agents']
            query=clean(data['query'],3000)
            mode=data['mode']
            if mode not in MODES or type(actors) is not list or not 1<=len(actors)<=40:
                raise ValueError()
            result={}
            for owner in actors:
                last,notes=self.recall(project,integer(owner),mode,query)
                result[owner]=dict(last=last,notes=notes)
            return result
        if action in ('update','delete'):
            key=integer(data['id'])
            row=self.db.execute('SELECT version,owner,kind FROM memories WHERE project=? AND id=?',(project,key)).fetchone()
            if not row or row[0]!=integer(data['version']):
                raise MemoryConflict('Este recuerdo cambió o ya no existe. Actualiza la lista.')
            if action=='delete':
                self.db.execute('DELETE FROM memory_terms WHERE note=?',(key,))
                self.db.execute('DELETE FROM memories WHERE project=? AND id=?',(project,key))
                return {'deleted':key}
        elif action!='create':
            raise ValueError()
        title=clean(data['title'],90)
        body=clean(data['body'],1500)
        shared,pinned,archived=(data.get(k,False) for k in ('shared','pinned','archived'))
        if not body or any(type(v) is not bool for v in (shared,pinned,archived)):
            raise ValueError()
        if action=='create':
            owner=integer(data['owner'],0)
            kind=data['kind']
            if kind not in KINDS[:-1] or (not owner and not shared) or archived:
                raise ValueError()
            key=self.insert(project,owner,kind,title,body,shared,pinned)
        else:
            if not row[1] and not shared:
                raise ValueError()
            self.db.execute('''UPDATE memories SET title=?,body=?,shared=?,pinned=?,archived=?,version=version+1
                               WHERE project=? AND id=?''',(title,body,shared,pinned,archived,project,key))
            self.index(project,key,title,body)
        return dict(id=key)
