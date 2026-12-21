"""Pruebas sin cuentas ni red. python3 -B tests/motor_test.py"""
from pathlib import Path
import json
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import motor
from providers import decode


def data():
    return dict(project="Demo", idea="Prototipo", task="Primera", meeting=False, roots=[1],
                agents=[dict(id=i, name=str(i), role="Agente", model="", provider=k,
                             boss=i-1, skills=[], style="", directive="", memory="")
                        for i,k in enumerate(['gemini','codex','claude'],1)])


class Engine(unittest.TestCase):
    def test_validation(self):
        for key,value in [('boss',3),('id',2),('model','--help'),('provider','interno')]:
            d=data()
            d['agents'][0][key]=value
            with self.assertRaises(ValueError):
                motor.Run(d)

    def test_chain(self):
        stream=[]
        def ask(provider, model, prompt, context, stop):
            i=int(context['perfil']['name'])
            stream.append((provider,context['fase']))
            self.assertNotIn('history', context)
            if context['fase']=='cierre':
                self.assertEqual(context['informes'],[{'agente':str(i+1),'resumen':'reporte'+str(i+1)}])
                self.assertNotIn('privado',str(context))
            return dict(answer=json.dumps(dict(respuesta='privado',resumen='reporte'+str(i),
                delegar=[dict(id=n,tarea='objetivo') for n in [i,i+1,i+1,3,200]])),usage=None)
        with patch.object(motor,'invoke',ask):
            run=motor.Run(data())
            run.run()
        self.assertFalse(run.failed)
        self.assertEqual(stream,[('gemini','encargo'),('codex','encargo'),('claude','encargo'),
                                 ('codex','cierre'),('gemini','cierre')])
        self.assertEqual([e['to'] for e in run.events if e['kind']=='report'],[2,1,0])

    def test_failure(self):
        with patch.object(motor,'invoke',side_effect=RuntimeError('NO MOSTRAR')):
            run=motor.Run(data());run.run()
        self.assertTrue(run.failed)
        self.assertNotIn('NO MOSTRAR', str(run.events))

    def test_usage(self):
        c=decode('codex', b'{"type":"item.completed","item":{"type":"agent_message","text":"hola"}}\n{"type":"turn.completed","usage":{"input_tokens":15,"cached_input_tokens":9,"output_tokens":5}}')
        self.assertEqual(c['usage']['total'],20)
        a=decode('claude',b'{"type":"result","is_error":false,"result":"hola","usage":{"input_tokens":2,"output_tokens":5,"cache_read_input_tokens":3,"cache_creation_input_tokens":2}}')
        self.assertEqual(a['usage']['total'],12)
        g=decode('gemini',b'{"response":"hola","stats":{"models":{"foo":{"tokens":{"prompt":4,"input":2,"candidates":5,"total":12}}}}}')
        self.assertEqual(g['usage'],dict(input=4,output=5,total=12))

if __name__=='__main__':
    unittest.main()
