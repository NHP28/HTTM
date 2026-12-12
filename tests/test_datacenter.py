import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from datacenter import engine,providers
from datacenter.simulator import Priority,SCENARIOS,make_trace,simulate,audit_schedule,PAPER_EXPRESSION,BEST_FIT_EXPRESSION


class EvolutionTests(unittest.TestCase):
    def test_expiry_feedback_counts_train_rejections_without_leaking_other_splits(self):
        jobs=[{'id':i,'arrival':0.,'duration':10.,'cpu':.9,'ram':.1} for i in range(4)]
        jobs.append({'id':4,'arrival':1.,'duration':10.,'cpu':.2,'ram':.1})
        splits={name:[{'jobs':jobs,'sha256':name,'source':'alibaba2018','count':len(jobs),
                       'horizon':2.,'machine_capacity':[1.,1.]}]
                for name in ('train','validation','test')}
        prompts=[]

        def fake(messages):
            prompts.append(json.loads(messages[-1]['content']))
            return {'text':'{"expression":"-(a+b)","rationale":"fixture"}'}

        cfg={'provider':'api','dataset':'alibaba2018','initial_policy':'paper','feedback':'expiry',
             'count':60,'machines':4,'max_wait':0,'rounds':2,'train_windows':1,
             'validation_windows':1,'test_windows':1}
        with (tempfile.TemporaryDirectory() as tmp,patch.object(engine,'STORE',Path(tmp)),
              patch.object(engine.public_data,'workloads',return_value=splits)):
            result=engine.train(cfg,api_proposer=fake,publish_latest=False)
            self.assertFalse((Path(tmp)/'latest.json').exists())
        example=prompts[0]['expiry_feedback']['parent_worst_windows'][0]
        self.assertEqual((example['admitted'],example['paper_admitted']),(4,4))
        self.assertEqual(example['expiry_counts']['cpu'],1)
        self.assertEqual(sum(example['expiry_counts'].values()),1)
        for prompt in prompts:
            self.assertEqual(prompt['current_train_metrics']['trace_hashes'],['train'])
            self.assertNotIn('"validation"',json.dumps(prompt))
            self.assertNotIn('"test"',json.dumps(prompt))
        self.assertEqual(result['comparisons'][2]['accepted_rate'],.8)
        self.assertNotIn('expiry_counts',result['comparisons'][2]['per_trace'][0])

    def test_paper_warm_start_is_explicit_and_feedback_excludes_test(self):
        prompts=[]
        def fake(messages):
            prompts.append(json.loads(messages[-1]['content']))
            expression='mean_wait + a' if len(prompts)==1 else PAPER_EXPRESSION
            return {'text':json.dumps({'expression':expression,'rationale':'fixture'})}
        with tempfile.TemporaryDirectory() as tmp,patch.object(engine,'STORE',Path(tmp)):
            result=engine.train({'provider':'api','initial_policy':'paper','count':60,'machines':4,'horizon':30,'rounds':2},api_proposer=fake)
            protocol=json.loads((Path(tmp)/result['run_id']/'protocol.json').read_text())
        self.assertEqual(result['initial_expression'],PAPER_EXPRESSION)
        self.assertEqual(result['paper_role'],'initial_and_evaluation')
        self.assertEqual(protocol['initial_policy'],'paper')
        self.assertEqual(prompts[0]['current_program'],PAPER_EXPRESSION)
        self.assertEqual(prompts[1]['recent_feedback'][0]['error'],'Unknown priority variable')
        for prompt in prompts:
            self.assertNotIn('test',prompt)
            self.assertNotIn('validation',prompt)

    def test_duplicate_proposals_reuse_evaluation_without_extra_requests(self):
        calls=[]
        def fake(messages):
            calls.append(messages)
            return {'text':'{"expression":"-(a + b)","rationale":"duplicate"}'}
        with tempfile.TemporaryDirectory() as tmp,patch.object(engine,'STORE',Path(tmp)),patch.object(engine,'evaluate',wraps=engine.evaluate) as evaluate:
            result=engine.train({'provider':'api','count':60,'machines':4,'horizon':30,'rounds':2},api_proposer=fake)
        self.assertEqual(len(calls),2)
        self.assertEqual(result['duplicate_candidates'],2)
        self.assertEqual(result['unique_candidates'],1)
        self.assertEqual(evaluate.call_count,2)  # Initial train plus final validation.
        self.assertEqual(result['selected']['id'],0)

    def test_paper_no_evolution_keeps_initial_parent_without_feedback(self):
        prompts=[]
        def fake(messages):
            prompts.append(json.loads(messages[-1]['content']))
            return {'text':json.dumps({'expression':PAPER_EXPRESSION,'rationale':'fixture'})}
        with tempfile.TemporaryDirectory() as tmp,patch.object(engine,'STORE',Path(tmp)):
            engine.train({'provider':'api','initial_policy':'paper','mode':'no_evolution','count':60,'machines':4,'horizon':30,'rounds':2},api_proposer=fake)
        self.assertEqual(prompts[0],prompts[1])
        self.assertNotIn('recent_feedback',prompts[0])
        self.assertEqual(prompts[0]['current_program'],PAPER_EXPRESSION)

    def test_api_programs_logged_without_test_leakage(self):
        prompts=[]
        def fake(messages):
            prompts.append(messages)
            return {'text':json.dumps({'expression':'-(a+b)','rationale':'Test transport only'}),'usage':{'total_tokens':12},'model':'unit-test-only'}
        with tempfile.TemporaryDirectory() as tmp,patch.object(engine,'STORE',Path(tmp)):
            result=engine.train({'provider':'api','count':60,'machines':4,'horizon':30,'rounds':2},api_proposer=fake)
            self.assertEqual(len(prompts),2)
            self.assertTrue(result['llm_used'])
            self.assertEqual(result['initial_policy'],'best_fit')
            self.assertEqual(result['history'][0]['expression'],BEST_FIT_EXPRESSION)
            self.assertEqual(result['evidence_kind'],'injected_test_provider')
            self.assertEqual(result['api_calls'],2)
            self.assertEqual(result['api_responses'],2)
            self.assertEqual(result['usage']['total_tokens'],24)
            self.assertNotIn(PAPER_EXPRESSION,json.dumps(prompts))
            self.assertEqual(json.loads(prompts[0][-1]['content'])['current_program'],BEST_FIT_EXPRESSION)
            selection=json.loads((Path(tmp)/result['run_id']/'selection.json').read_text())
            self.assertEqual(selection['selected_id'],result['selected']['id'])
            self.assertFalse(selection['test_evaluation_started'])
            self.assertTrue(all(a['valid'] for row in result['comparisons'] for a in row['audits']))
            self.assertTrue((Path(tmp)/result['run_id']/'prompt_001.json').exists())
            self.assertTrue((Path(tmp)/result['run_id']/'candidate_001.py').exists())
            for messages in prompts:
                data=json.loads(messages[-1]['content'])
                self.assertNotIn('validation',data)
                self.assertNotIn('test',data)
                self.assertEqual(data['current_train_metrics']['trace_hashes'],result['dataset_hashes']['train'])
            self.assertTrue(set(result['dataset_hashes']['train']).isdisjoint(result['dataset_hashes']['test']))
            self.assertEqual(len(result['comparisons']),5)

    def test_no_evolution_reuses_same_parent(self):
        prompts=[]
        def fake(messages):
            prompts.append(json.loads(messages[-1]['content']))
            return {'text':'{"expression":"-(a+b)","rationale":"test"}'}
        with tempfile.TemporaryDirectory() as tmp,patch.object(engine,'STORE',Path(tmp)):
            engine.train({'provider':'api','mode':'no_evolution','count':60,'machines':4,'horizon':30,'rounds':2},api_proposer=fake)
        self.assertEqual(prompts[0],prompts[1])
        self.assertNotIn('previous_programs',prompts[0])

    def test_malicious_candidate_is_rejected_without_execution(self):
        def fake(messages):
            return {'text':json.dumps({'expression':"__import__('os').getcwd()"})}
        with tempfile.TemporaryDirectory() as tmp,patch.object(engine,'STORE',Path(tmp)):
            result=engine.train({'provider':'api','count':60,'machines':4,'horizon':30,'rounds':1},api_proposer=fake)
        self.assertFalse(result['history'][1]['valid'])
        self.assertEqual(result['selected']['id'],0)

    def test_missing_configuration_never_falls_back_to_offline(self):
        with patch.object(providers,'settings',return_value={'configured':False}):
            with self.assertRaises(ValueError):engine.train({'provider':'api'})

    def test_offline_mutation_represents_best_fit_parent(self):
        # With zero mutation noise the coefficients must represent the same
        # function as the initial policy, rather than secretly seeding the paper.
        class ZeroNoise:
            def integers(self,*args):return 1
            def choice(self,*args,**kwargs):return np.array([0])
            def normal(self,*args):return np.zeros(args[-1])
        expression,coeff,_=engine.offline_proposal({'coefficients':engine.INITIAL_COEFFICIENTS},ZeroNoise())
        free=np.array([[1.,.5],[.7,.8]])
        np.testing.assert_allclose(Priority(expression).scores(.2,.1,free),Priority(BEST_FIT_EXPRESSION).scores(.2,.1,free))
        self.assertEqual(coeff,[0,0,1,0,0,0,0,0])
