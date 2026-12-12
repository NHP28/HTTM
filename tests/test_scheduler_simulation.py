import copy
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from datacenter.simulator import (
    Priority, SCENARIOS, make_trace, simulate, audit_schedule,
    PAPER_EXPRESSION, BEST_FIT_EXPRESSION,
)


class SimulatorTests(unittest.TestCase):
    def test_same_trace_is_deterministic(self):
        trace=make_trace(7,'bursty',80,40)
        self.assertEqual(trace,make_trace(7,'bursty',80,40))
        a=simulate(trace,PAPER_EXPRESSION,4,4,True)
        b=simulate(trace,PAPER_EXPRESSION,4,4,True)
        self.assertEqual(a,b)
        self.assertTrue(audit_schedule(trace,a)['valid'])

    def test_resource_conservation_all_scenarios(self):
        for scenario in SCENARIOS:
            trace=make_trace(12,scenario,100,40)
            for expression in (None,PAPER_EXPRESSION,'-(a+b)'):
                result=simulate(trace,expression,4,3,True)
                audit=audit_schedule(trace,result)
                self.assertLessEqual(audit['max_resource_load'],1+1e-8)
                metrics=result['metrics']
                self.assertEqual(metrics['completed']+metrics['rejected'],trace['count'])
                self.assertEqual(metrics['accepted'],metrics['completed'])

    def test_capacity_is_released_before_new_arrivals(self):
        trace={'horizon':10,'count':2,'sha256':'manual','jobs':[
            {'id':0,'arrival':0,'duration':2,'cpu':1.,'ram':1.},
            {'id':1,'arrival':2,'duration':2,'cpu':1.,'ram':1.}]}
        result=simulate(trace,None,1,0,True)
        self.assertEqual(result['metrics']['accepted'],2)
        self.assertEqual(result['metrics']['mean_wait'],0)
        self.assertTrue(audit_schedule(trace,result)['valid'])

    def test_deadline_applies_and_overload_can_reject(self):
        trace={'horizon':10,'count':2,'sha256':'manual','jobs':[
            {'id':0,'arrival':0,'duration':5,'cpu':1.,'ram':1.},
            {'id':1,'arrival':0,'duration':2,'cpu':1.,'ram':1.}]}
        result=simulate(trace,None,1,1,True)
        self.assertEqual(result['rejected_ids'],[1])
        self.assertTrue(audit_schedule(trace,result)['valid'])
        corrupted=copy.deepcopy(result);corrupted['starts'][1]=0;corrupted['assignments'][1]=0;corrupted['rejected_ids']=[]
        with self.assertRaises(AssertionError):audit_schedule(trace,corrupted)

    def test_priority_interpreter_and_rejection(self):
        free=np.array([[1.,.5],[.7,.8]])
        scores=Priority(PAPER_EXPRESSION).scores(.2,.1,free)
        u,v=.2/free[:,0],.1/free[:,1]
        np.testing.assert_allclose(scores,-(u+v+u/v+v/u))
        np.testing.assert_array_equal(Priority('1').scores(.2,.1,free),[1,1])
        self.assertTrue(np.all(np.isfinite(Priority('1/(a-a)').scores(.2,.1,free))))
        for bad in ["__import__('os')",'free_cpu[0]','cpu.__class__','cpu**999','(lambda:1)()', 'True','1e999','minimum(a)', 'a if a else b']:
            with self.assertRaises((ValueError,SyntaxError)):Priority(bad)
