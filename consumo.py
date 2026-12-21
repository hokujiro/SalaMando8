"""Registro de consultas de Sala. Importes enteros en milmillonésimas de USD."""
import json
import re
import time
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from providers import MODEL, NAMES
from workspaces import project_id

UNIT = 10**9
# USD por millón de tokens de entrada, salida, lectura y escritura de caché.
# Tarifas estándar de texto. Fuentes y reglas para contextos largos en README.md.
RATES = {
    'codex': {
        'gpt-6.3-astra': (8,40,.4,10), 'gpt-6.2-sol': (2,10,.1,2.5),
        'gpt-6.1-terra': (1,5,.05,1.25), 'gpt-6-luna': (.1,.5,.01,.125),
        'gpt-5.3-codex': (1.75,14,.175,1.75), 'gpt-5.4': (2.5,15,.25,2.5)
    },
    'claude': {
        'claude-opus-5-5': (4,20,.2,5), 'claude-sonnet-5-5': (2,10,.1,2.5),
        'claude-opus-5': (5,25,.5,6.25), 'claude-sonnet-5': (2,10,.2,2.5),
        'claude-opus-4-6': (5,25,.5,6.25), 'claude-sonnet-4-6': (3,15,.3,3.75),
        'claude-sonnet-4-5': (3,15,.3,3.75), 'claude-haiku-4-5': (1,5,.1,1.25)
    },
    'gemini': {
        'gemini-3.1-pro-preview': (2,12,.2,2), 'gemini-3.5-flash-lite': (.30,2.50,.03,.30),
        'gemini-2.5-flash-lite': (.1,.4,.01,.1)
    }
}
SCOPES={'project':'del proyecto','task':'de la tarea','agent':'del agente'}
SUMS="""coalesce(sum(tokens),0) total, coalesce(sum(inp),0) input, coalesce(sum(out),0) output,
        coalesce(sum(cached),0) cached, coalesce(sum(written),0) written,
        coalesce(sum(thoughts),0) reasoning, count(*) calls, count(*)-count(tokens) unknown,
        coalesce(sum(amount),0) amount, count(*)-count(amount) unpriced,
        coalesce(sum(source='cli'),0) reported, coalesce(sum(source='rate'),0) estimated"""


def require(value):
    if not value:
        raise ValueError()


def natural(n,maximum=10**12):
    require(type(n) is int and 0<=n<=maximum)
    return n


def money(value, places=9):
    require(type(value) in (str,int,float) and len(str(value))<=30)
    try:
        n=Decimal(str(value))
        require(n.is_finite() and 0<=n<=1000000 and (not n or n.adjusted()>=-15))
        return int((n*(10**places)).to_integral_value(rounding=ROUND_HALF_UP))
    except InvalidOperation as exc:
        raise ValueError() from exc


def model_name(value):
    require(type(value) is str and (not value or MODEL.fullmatch(value)))
    return value


def project_budget(config):
    require(type(config) is dict)
    tokens=natural(config.get('tokens',0))
    amount=money(config.get('usd',0))
    if config.get('usd') and Decimal(str(config['usd'])) and not amount:
        raise ValueError()
    warn=config.get('warn',80)
    pause=config.get('pause',False)
    period=config.get('period','all')
    require(type(warn) is int and 1<=warn<=99 and type(pause) is bool and period in ('all','month'))
    return (tokens,amount,warn,pause,period)


def month_start():
    now=time.localtime()
    return int(time.mktime((now.tm_year,now.tm_mon,1,0,0,0,0,0,-1))*1000)


def rows(cursor):
    fields=[f[0] for f in cursor.description]
    return [dict(zip(fields,row)) for row in cursor]


def default_rates(provider,model,inputs):
    # Las CLI pueden devolver un identificador de versión fechado.
    name=re.sub(r'-20[0-9]{6}$','',model) if provider=='claude' else model
    price=RATES.get(provider,{}).get(name)
    if not price:
        return None
    if name=='gemini-3.1-pro-preview' and inputs>200000:
        return (4,18,.4,4)
    if provider=='codex' and inputs>272000 and name!='gpt-5.3-codex':
        i,o,c,w=price
        return (i*2,o*1.5,c*2,w*2)
    return price


def cost(parts,provider,custom):
    result=Decimal(0)
    missing=set()
    for part in parts:
        if not part['input'] and not part['output']:
            return None,set()
        name=part['model']
        price=custom.get((provider,name))
        if not price:
            price=default_rates(provider,name,part['input'])
        if not price:
            missing.add(name)
            continue
        i,o,read,write=(Decimal(str(v)) for v in price)
        plain=part['input']-part['cached']-part['written']
        result+=plain*i+part['cached']*read+part['written']*write
        if provider=='claude' and (provider,name) not in custom:
            result+=part['longWrite']*(2*i-write)
        result+=(part['output']+part['reasoning'])*o
    if missing or not parts or result>10**12:
        return None,missing
    return int((result*1000).to_integral_value(rounding=ROUND_HALF_UP)),set()


def quote(provider,model,usage,billing,custom):
    usage=usage or {}
    billing=billing or {}
    total=natural(usage.get('total',0)) or None
    inp=natural(usage.get('input',0))
    out=natural(usage.get('output',0))
    parts=[]
    if total and (inp or out):
        for raw in billing.get('parts') or [usage]:
            tokens=natural(raw.get('input',0))
            written=min(tokens,natural(raw.get('written',0)))
            cached=min(tokens-written,natural(raw.get('cached',0)))
            output=natural(raw.get('output',0))
            thoughts=max(0,raw.get('total',0)-tokens-output) if provider=='gemini' else 0
            parts.append(dict(model=raw.get('model') or model,input=tokens,output=output,
                cached=cached,written=written,longWrite=min(written,natural(raw.get('longWrite',0))),
                reasoning=natural(raw.get('reasoning',thoughts))))
    if 'usd' in billing:
        amount=money(billing['usd'])
        source='cli'
    else:
        amount,_=cost(parts,provider,custom)
        source='rate' if amount is not None else 'unknown'
    return total,inp,out,parts,amount,source


class Spending:
    def __init__(self,db):
        self.db=db
        db.executescript('''
            CREATE TABLE IF NOT EXISTS spend_tasks(
                project TEXT, task TEXT, kind TEXT, created INTEGER, pending TEXT,
                PRIMARY KEY(project,task));
            CREATE TABLE IF NOT EXISTS spend_entries(
                project TEXT, task TEXT, seq INTEGER, agent INTEGER, step TEXT, at INTEGER,
                provider TEXT, model TEXT, inp INTEGER, out INTEGER, cached INTEGER, written INTEGER,
                thoughts INTEGER, tokens INTEGER, parts TEXT, amount INTEGER, source TEXT,
                PRIMARY KEY(project,task,seq));
            CREATE INDEX IF NOT EXISTS spend_agents ON spend_entries(project,agent,at);
            CREATE INDEX IF NOT EXISTS spend_time ON spend_entries(project,at);
            CREATE TABLE IF NOT EXISTS spend_rates(
                project TEXT, provider TEXT, model TEXT, rates TEXT, PRIMARY KEY(project,provider,model));
            CREATE TABLE IF NOT EXISTS spend_limits(
                id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT, scope TEXT, subject TEXT,
                tokens INTEGER, amount INTEGER, warn INTEGER, pause INTEGER, period TEXT,
                UNIQUE(project,scope,subject));
            CREATE TABLE IF NOT EXISTS spend_alerts(
                id INTEGER PRIMARY KEY AUTOINCREMENT, project TEXT, scope TEXT, subject TEXT,
                policy INTEGER, cycle INTEGER, metric TEXT, level TEXT, used INTEGER, cap INTEGER,
                at INTEGER, seen INTEGER DEFAULT 0, UNIQUE(policy,cycle,metric,level));
        ''')
        with db:
            for project,key,pending in db.execute('SELECT project,task,pending FROM spend_tasks WHERE pending IS NOT NULL').fetchall():
                self.end_quick(project,key,*json.loads(pending),None)

    def rates(self,project):
        return {(p,m):json.loads(r) for p,m,r in self.db.execute(
            'SELECT provider,model,rates FROM spend_rates WHERE project=?',(project,))}

    def record(self,project,key,seq,agent,provider,model,usage,billing,at,step=''):
        total,inp,out,parts,amount,source=quote(provider,model,usage,billing,self.rates(project))
        actual=parts[0]['model'] if len(parts)==1 else model if not parts else 'varios'
        values=[sum(x[k] for x in parts) for k in ('cached','written','reasoning')]
        self.db.execute('INSERT OR IGNORE INTO spend_entries VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                        (project,key,seq,agent,step,at,provider,actual,inp,out,*values,total,json.dumps(parts),amount,source))

    def save(self,key,run,before,creation):
        project=run.data.get('projectKey')
        if not project:
            return
        if creation or not self.has_task(project,key):
            kind='flow' if run.flow else 'meeting' if run.meeting else 'run'
            self.start(project,key,kind,run.events[0]['at'])
            if run.data.get('spendLimit'):
                self.set_limit(project,'task',key,run.data['spendLimit'])
            before=0
        changed=set()
        for seq in range(before,len(run.events)):
            event=run.events[seq]
            if event['kind']=='usage':
                i=event['agent']
                agent=run.members[i]
                self.record(project,key,seq,i,agent['provider'],agent['model'],event.get('usage'),
                            event.get('billing'),event['at'],event.get('step',''))
                changed.add(i)
        for i in changed:
            self.check(project,key,i)

    def has_task(self,project,key):
        return self.db.execute('SELECT 1 FROM spend_tasks WHERE project=? AND task=?',(project,key)).fetchone()

    def start(self,project,key,kind,at,pending=None):
        self.db.execute('INSERT INTO spend_tasks VALUES(?,?,?,?,?)',(project,key,kind,at,pending))

    def begin_quick(self,project,key,agent,provider,model):
        project_id(project)
        model_name(model)
        require(provider in NAMES)
        require(natural(agent,2**63-1)>0 and re.fullmatch('[a-f0-9-]{36}',key))
        require(not self.has_task(project,key))
        reason=self.guard(project,key,agent)
        if reason:
            return reason
        self.start(project,key,'quick',int(time.time()*1000),json.dumps([agent,provider,model]))
        return ''

    def end_quick(self,project,key,agent,provider,model,result):
        self.db.execute('UPDATE spend_tasks SET pending=NULL WHERE project=? AND task=?',(project,key))
        result=result or {}
        self.record(project,key,0,agent,provider,model,result.get('usage'),result.get('billing'),int(time.time()*1000))
        self.check(project,key,agent)

    def import_history(self,project,items):
        require(type(items) is list and len(items)<=100)
        changed=False
        for item in items:
            key=item['key']
            if self.has_task(project,key):
                continue
            at=natural(item['at'],10**14)
            if item.get('quick'):
                require(re.fullmatch('old-[0-9]+-[0-9]+',key))
                require(item['provider'] in NAMES and type(item.get('usage')) in (dict,type(None)))
                self.start(project,key,'quick',at)
                self.record(project,key,0,natural(item['agent']),item['provider'],model_name(item['model']),
                            item.get('usage'),None,at)
            else:
                require(re.fullmatch('[a-f0-9-]{36}',key))
                owner=self.db.execute('SELECT project FROM memory_runs WHERE run=?',(key,)).fetchone()
                if owner and owner[0]!=project:
                    continue
                if self.db.execute('SELECT 1 FROM spend_tasks WHERE task=?',(key,)).fetchone():
                    continue
                found=self.db.execute('SELECT 1 FROM runs WHERE key=? AND payload IS NULL',(key,)).fetchone()
                legacy=item.get('legacy')
                if not found and legacy is None:
                    continue
                if found:
                    events=((seq,json.loads(raw)) for seq,raw in self.db.execute(
                        'SELECT seq,event FROM events WHERE run=?',(key,)))
                else:
                    require(type(legacy) is list and len(legacy)<=1000)
                    require(not self.db.execute('SELECT 1 FROM runs WHERE key=?',(key,)).fetchone())
                    events=enumerate(legacy)
                self.start(project,key,'flow' if item.get('flow') else 'meeting' if item.get('meeting') else 'run',at)
                profiles={a['id']:a for a in item['agents']}
                for seq,e in events:
                    if e['kind']!='usage':
                        continue
                    agent=natural(e['agent'])
                    a=profiles.get(agent,{})
                    require(type(a) is dict and type(e.get('usage')) in (dict,type(None)))
                    require(a.get('provider','') in ('',*NAMES))
                    self.record(project,key,seq,agent,a.get('provider',''),model_name(a.get('model','')),
                                e.get('usage'),e.get('billing') if found else None,natural(e['at'],10**14),
                                e.get('step','') if found else '')
            changed=True
        if changed:
            self.check(project)
        return {}

    def limits(self,project,key=None,agent=None):
        sql='SELECT * FROM spend_limits WHERE project=?'
        args=[project]
        if key is not None:
            sql+=" AND (scope='project' OR (scope='agent' AND subject=?) OR (scope='task' AND subject=?))"
            args.extend((str(agent),key))
        return rows(self.db.execute(sql,args))

    def set_limit(self,project,scope,subject,config):
        require(scope in SCOPES and type(subject) is str and type(config) is dict)
        if scope=='project':
            require(not subject)
        if scope=='task':
            require(self.has_task(project,subject) and config.get('period','all')=='all')
        if scope=='agent':
            require(re.fullmatch('[1-9][0-9]{0,17}',subject))
        values=project_budget(config)
        existing=self.db.execute('SELECT tokens,amount,warn,pause,period FROM spend_limits WHERE project=? AND scope=? AND subject=?',
                                 (project,scope,subject)).fetchone()
        if existing==values:
            return
        self.db.execute('DELETE FROM spend_limits WHERE project=? AND scope=? AND subject=?',(project,scope,subject))
        self.db.execute('UPDATE spend_alerts SET seen=1 WHERE project=? AND scope=? AND subject=?',(project,scope,subject))
        if values[0] or values[1]:
            self.db.execute('INSERT INTO spend_limits(project,scope,subject,tokens,amount,warn,pause,period) VALUES(?,?,?,?,?,?,?,?)',
                            (project,scope,subject,*values))
            self.check(project)

    def usage(self,limit):
        sql='SELECT '+SUMS+' FROM spend_entries WHERE project=? AND at>=?'
        args=[limit['project'],month_start() if limit['period']=='month' else 0]
        if limit['scope']!='project':
            sql+=' AND '+('agent' if limit['scope']=='agent' else 'task')+'=?'
            args.append(limit['subject'])
        return rows(self.db.execute(sql,args))[0]

    @staticmethod
    def levels(limit,usage):
        for metric,count,missing in [('tokens','total','unknown'),('amount','amount','unpriced')]:
            cap=limit[metric]
            if not cap:
                continue
            used=usage[count]
            if usage[missing]:
                yield metric,'unknown',used,cap
            if used>=cap:
                yield metric,'full',used,cap
            elif used*100>=cap*limit['warn']:
                yield metric,'near',used,cap

    def check(self,project,key=None,agent=None):
        for limit in self.limits(project,key,agent):
            cycle=month_start() if limit['period']=='month' else 0
            for metric,level,used,cap in self.levels(limit,self.usage(limit)):
                self.db.execute('''INSERT OR IGNORE INTO spend_alerts
                    (project,scope,subject,policy,cycle,metric,level,used,cap,at)
                    VALUES(?,?,?,?,?,?,?,?,?,?)''',(project,limit['scope'],limit['subject'],limit['id'],cycle,
                                                     metric,level,used,cap,int(time.time()*1000)))

    def guard(self,project,key,agent):
        if not project:
            return ''
        for limit in self.limits(project,key,agent):
            if not limit['pause']:
                continue
            for metric,level,_,_ in self.levels(limit,self.usage(limit)):
                if level=='near':
                    continue
                reason='No se puede comprobar el presupuesto' if level=='unknown' else 'Presupuesto agotado'
                return reason+' '+SCOPES[limit['scope']]+' ('+('tokens' if metric=='tokens' else 'USD')+'). Revisa Consumo y presupuestos.'
        return ''

    def set_rate(self,project,data):
        provider=data['provider']
        name=model_name(data['model'])
        require(provider in NAMES)
        if data.get('remove') is True:
            self.db.execute('DELETE FROM spend_rates WHERE project=? AND provider=? AND model=?',(project,provider,name))
        else:
            prices=data['rates']
            require(type(prices) is list and len(prices)==4)
            parsed=[money(x,6)/10**6 for x in prices]
            require(all(Decimal(str(n))==Decimal(str(p)) for n,p in zip(prices,parsed)))
            prices=parsed
            self.db.execute('INSERT OR REPLACE INTO spend_rates VALUES(?,?,?,?)',(project,provider,name,json.dumps(prices)))
        # Solo valorar importes pendientes. Las consultas ya valoradas conservan su importe.
        custom=self.rates(project)
        pending=self.db.execute("""SELECT task,seq,parts FROM spend_entries WHERE project=? AND provider=?
                                  AND amount IS NULL AND tokens IS NOT NULL""",(project,provider)).fetchall()
        for task,seq,parts in pending:
            amount,_=cost(json.loads(parts),provider,custom)
            if amount is not None:
                self.db.execute("UPDATE spend_entries SET amount=?,source='rate' WHERE project=? AND task=? AND seq=?",
                                (amount,project,task,seq))
        self.check(project)

    def alerts(self,projects,unread=False):
        placeholders=','.join('?'*len(projects))
        sql='SELECT * FROM spend_alerts WHERE project IN ('+placeholders+')'
        if unread:
            sql+=' AND seen=0'
        return rows(self.db.execute(sql+' ORDER BY id DESC LIMIT 100',projects))

    def dashboard(self,project,projects,period):
        require(period in ('month','all'))
        since=month_start() if period=='month' else 0
        totals=rows(self.db.execute('SELECT project,'+SUMS+' FROM spend_entries WHERE project IN ('+
                    ','.join('?'*len(projects))+') AND at>=? GROUP BY project',[*projects,since]))
        entries=rows(self.db.execute('SELECT task,agent,step,provider,model,max(at) at,'+SUMS+
                    ' FROM spend_entries WHERE project=? AND at>=? GROUP BY task,agent,step,provider,model ORDER BY at DESC',(project,since)))
        tasks=rows(self.db.execute('SELECT task,kind,created FROM spend_tasks WHERE project=? AND (created>=? OR task IN '
                   '(SELECT task FROM spend_entries WHERE project=? AND at>=?)) ORDER BY created DESC',(project,since,project,since)))
        limits=[]
        for key in projects:
            for policy in self.limits(key):
                if key==project or policy['scope']=='project':
                    policy['usage']=self.usage(policy)
                    limits.append(policy)
        custom=self.rates(project)
        missing=set()
        for provider,parts in self.db.execute('SELECT provider,parts FROM spend_entries WHERE project=? AND amount IS NULL',(project,)):
            if provider in NAMES:
                missing.update((provider,n) for n in cost(json.loads(parts),provider,custom)[1])
        return dict(totals=totals,entries=entries,tasks=tasks,limits=limits,alerts=self.alerts(projects),
                    custom=[dict(provider=p,model=m,rates=r) for (p,m),r in custom.items()],
                    missing=sorted(missing),rates=RATES)

    def handle(self,data):
        project=project_id(data['project'])
        action=data['action']
        if action=='import':
            return self.import_history(project,data['items'])
        if action=='limit':
            self.set_limit(project,data['scope'],data['subject'],data['limit'])
            return {}
        if action=='rate':
            self.set_rate(project,data)
            return {}
        if action=='task':
            key=data['task']
            if not self.has_task(project,key):
                return {}
            return self.usage(dict(project=project,period='all',scope='task',subject=key))
        projects=data.get('projects',[project])
        require(type(projects) is list and 1<=len(projects)<=500 and project in projects)
        projects=list(dict.fromkeys(project_id(k) for k in projects))
        if action=='summary':
            return self.dashboard(project,projects,data.get('period','all'))
        if action=='alerts':
            return self.alerts(projects,True)
        if action=='read':
            self.db.executemany('UPDATE spend_alerts SET seen=1 WHERE project=? AND id<=?',
                                ((k,natural(data['through'])) for k in projects))
            return {}
        raise ValueError()
