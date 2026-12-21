"""Costes y alertas con datos simulados. Sin llamadas a proveedores."""
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from autonomia_test import Scheduler, Conflict, motor, team, assign, answer, done
from procesos_test import flow, step
from providers import metrics
from consumo import month_start


def call(s,action='summary',project='demo',**kwargs):
    return s.spend(dict(project=project,action=action,**kwargs))


def limit(s,scope='project',subject='',**fields):
    call(s,'limit',scope=scope,subject=subject,limit=fields)


def quick(s,result=None,agent=1,provider='codex',model='gpt-5.4',project='demo'):
    tracking=dict(project=project,key=str(uuid4()),agent=agent)
    s.quick(tracking,provider,model,lambda:result if result is not None else answer())
    return tracking['key']


def response(provider,**raw):
    tokens,billing=metrics(provider,raw)
    return dict(usage=tokens,billing=billing)


class SpendingTest(unittest.TestCase):
    def test_api_prices_cache_reasoning_and_reported_amount(self):
        with Scheduler(':memory:') as s:
            quick(s,response('codex',usage=dict(input_tokens=10,cached_input_tokens=4,output_tokens=2)))
            quick(s,response('claude',usage=dict(input_tokens=4,output_tokens=1,cache_read_input_tokens=10,
                cache_creation_input_tokens=2,cache_creation=dict(ephemeral_1h_input_tokens=1)),
                modelUsage={'claude-sonnet-4-5-20250202':{}}),provider='claude',model='sonnet')
            gemini={'gemini-3.1-pro-preview':dict(tokens=dict(prompt=10,cached=3,candidates=5,thoughts=2,total=17)),
                    'gemini-2.5-flash-lite':dict(tokens=dict(prompt=10,candidates=1,total=11))}
            quick(s,response('gemini',stats={'models':gemini}),agent=2,provider='gemini',model='auto')
            quick(s,response('claude',total_cost_usd=0.0123456789,usage=dict(input_tokens=1)),provider='claude',model='')
            data=call(s)
            u=data['totals'][0]
            self.assertEqual((u['cached'],u['written'],u['reasoning'],u['total']),(17,2,2,58))
            self.assertEqual((u['estimated'],u['reported'],u['unpriced']),(3,1,0))
            self.assertEqual(u['amount'],46000+39750+100000+12345679)
            self.assertEqual(len(data['entries']),4)

    def test_long_context_rate_and_missing_tariffs(self):
        with Scheduler(':memory:') as s:
            quick(s,response('codex',usage=dict(input_tokens=272001,output_tokens=2)))
            self.assertEqual(call(s)['totals'][0]['amount'],1360050000)
            quick(s,model='')
            quick(s,model='nuevo')
            self.assertEqual(call(s)['missing'],[('codex',''),('codex','nuevo')])
            call(s,'rate',provider='codex',model='',rates=[1,4,0,1])
            self.assertEqual(call(s)['totals'][0]['amount'],1360061000)
            call(s,'rate',provider='codex',model='',rates=[1,5,0,1])
            quick(s,model='')
            call(s,'rate',provider='codex',model='',remove=True)
            self.assertEqual(call(s)['totals'][0]['amount'],1360074000)
            self.assertEqual(call(s)['totals'][0]['unpriced'],1)
            quick(s,model='',project='other')
            self.assertEqual(call(s,project='other')['totals'][0]['unpriced'],1)

    def test_paused_after_first_call_and_restart(self):
        def invoke(p,m,t,c,stop):
            if c['fase']=='revisión':
                return answer(decision='aprobar')
            return assign(c) if c['perfil']['name']=='1' else answer()
        with tempfile.TemporaryDirectory() as d,patch.object(motor,'invoke',invoke):
            db=Path(d)/'data'
            with Scheduler(db) as s:
                s.submit('a',motor.Run(team(spendLimit=dict(tokens=5,pause=True))))
                with s.cv:
                    self.assertTrue(s.cv.wait_for(lambda:s.active['a'].state.get('budgetHold'),timeout=3))
                self.assertEqual(s.snapshot('a')['calls'],1)
                self.assertEqual(call(s,'alerts')[0]['level'],'full')
            with Scheduler(db) as s:
                self.assertTrue(s.snapshot('a')['paused'])
                with self.assertRaises(Conflict):
                    s.control('a','/resume')
                limit(s,'task','a',tokens=25,pause=True)
                s.control('a','/resume')
                self.assertFalse(done(s)['failed'])
                data=call(s)
                self.assertEqual(data['totals'][0]['total'],20)
                self.assertEqual(sum(r['amount'] for r in data['entries']),0)
                self.assertEqual(data['totals'][0]['unpriced'],4)
                self.assertEqual(len(call(s,'alerts')),1)
                self.assertEqual(call(s,'alerts')[0]['level'],'near')

    def test_alerts_are_idempotent_per_threshold_per_month(self):
        with Scheduler(':memory:') as s:
            limit(s,tokens=12,usd='0.00009',warn=75,period='month')
            quick(s)
            self.assertEqual(call(s,'alerts'),[])
            quick(s)
            alerts=call(s,'alerts')
            self.assertEqual([x['level'] for x in alerts],['near','near'])
            call(s,'read',through=alerts[0]['id'])
            for n in range(3):
                quick(s)
            limit(s,tokens=12,usd='0.00009',warn=75,period='month')
            self.assertEqual([x['level'] for x in call(s,'alerts')],['full','full'])
            self.assertEqual(len(call(s)['alerts']),4)
            with patch('consumo.month_start',return_value=int(time.time()*1000)+50000):
                self.assertEqual(call(s,period='month')['totals'],[])
                self.assertEqual(call(s)['limits'][0]['usage']['total'],0)
                self.assertEqual(call(s)['totals'][0]['total'],25)

    def test_block_unknown_price_and_separate_agents_projects(self):
        with Scheduler(':memory:') as s:
            limit(s,'agent','1',usd='.00005',pause=True)
            quick(s,model='nuevo')
            self.assertEqual(call(s,'alerts')[0]['level'],'unknown')
            with self.assertRaises(Conflict):
                quick(s)
            quick(s,agent=2)
            quick(s,project='other')
            call(s,'rate',provider='codex',model='nuevo',rates=[2,10,0,2])
            quick(s)
            with self.assertRaisesRegex(Conflict,'agotado'):
                quick(s)
            self.assertEqual(call(s)['totals'][0]['calls'],3)
            self.assertEqual(len(call(s,projects=['demo','other'])['totals']),2)
            self.assertFalse(call(s,'alerts',project='other'))

    def test_parallel_steps_and_peer_are_billed_once(self):
        barrier=threading.Barrier(2,timeout=3)
        def invoke(p,m,t,c,stop):
            barrier.wait()
            return answer()
        with Scheduler(':memory:') as s,patch.object(motor,'invoke',invoke):
            d=dict(flow(step('a',1),step('b',2)),projectKey='demo',parallel=2)
            s.submit('a',motor.Run(d))
            self.assertFalse(done(s)['failed'])
            self.assertEqual({(x['agent'],x['step']) for x in call(s)['entries']},{(1,'a'),(2,'b')})
            with patch.object(motor,'invoke',side_effect=[answer(consultar=dict(id=2,mensaje='ayuda')),answer(),answer()]):
                s.submit('b',motor.Run(team((0,1),guests=[2],chatLimit=1)))
                self.assertFalse(done(s,'b')['failed'])
            self.assertEqual({r['agent']:r['calls'] for r in call(s)['entries'] if r['task']=='b'},{1:2,2:1})

    def test_import_of_finished_and_old_direct_calls(self):
        with Scheduler(':memory:') as s,patch.object(motor,'invoke',return_value=answer()):
            key=str(uuid4())
            config=team((0,))
            s.submit(key,motor.Run(config))
            done(s,key)
            with s.cv,s.db:
                s.db.execute('DELETE FROM spend_tasks')
                s.db.execute('DELETE FROM spend_entries')
            items=[dict(key=key,at=0,agents=config['agents'])]
            call(s,'import',project='other',items=items)
            self.assertFalse(call(s,project='other')['tasks'])
            items.append(dict(key='old-1-0',at=month_start()-1,agent=1,quick=True,
                              provider='claude',model='',usage=answer()['usage']))
            for _ in range(2):
                call(s,'import',items=items)
            self.assertEqual(call(s)['totals'][0]['total'],10)
            self.assertEqual(call(s,period='month')['totals'][0]['total'],5)

    def test_quick_recovery_and_invalid_limits(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'data'
            with Scheduler(db) as s:
                for config in [dict(tokens=-1),dict(usd='nan'),dict(pause=1),dict(warn=100),dict(period='month')]:
                    with self.assertRaises(ValueError):
                        motor.Run(team(spendLimit=config))
                limit(s,tokens=10,pause=True)
                with s.cv,s.db:
                    s.spending.begin_quick('demo',str(uuid4()),1,'codex','')
            for _ in range(2):
                with Scheduler(db) as s:
                    self.assertEqual(call(s)['totals'][0]['unknown'],1)
                    self.assertEqual(len(call(s,'alerts')),1)
                    with self.assertRaises(Conflict):
                        quick(s)

