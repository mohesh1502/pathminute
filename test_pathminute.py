import unittest,subprocess,sys
from pathminute import analyze,page,load,unique
from pathlib import Path
folder=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_demo(self):
    d=analyze(load(folder/'demo.json'))
    self.assertEqual((d['elapsed_ms'],d['work_ms']),(5600,7000))
    self.assertEqual({r['name']:r['slack'] for r in d['tasks']},dict(compile=0,lint=4000,unit=0,docs=1200,package=0))
 def test_disconnected(self):
    self.assertEqual(analyze({'a':dict(ms=0,needs=[]),'b':dict(ms=3,needs=[])})['tasks'][0]['slack'],3)
 def test_bad(self):
    for r in [True,-1,1.5,'9',None,86400001]:
        with self.subTest(r=r),self.assertRaises(ValueError):analyze({'x':dict(ms=r,needs=[])})
 def test_cycles(self):
    for needs in [['x'],['z'],None,{},[[]]]:
        with self.subTest(needs=needs),self.assertRaises(ValueError):analyze({'x':dict(ms=1,needs=needs)})
 def test_ties(self):
    self.assertEqual([t['slack'] for t in analyze({'a':dict(ms=2,needs=[]),'b':dict(ms=2,needs=[])})['tasks']],[0,0])
 def test_duplicate(self):
    self.assertRaises(ValueError,unique,[('a',1),('a',2)])
 def test_empty(self):self.assertRaises(ValueError,analyze,{})
 def test_escape(self):self.assertNotIn('<img',page(analyze({'<img>':dict(ms=4,needs=[])})))
 def test_deep(self):
    self.assertEqual(analyze({str(i):dict(ms=1,needs=[str(i-1)] if i else []) for i in range(1500)})['elapsed_ms'],1500)
 def test_cli(self):
    p=subprocess.run([sys.executable,folder/'pathminute.py',folder/'demo.json','--html'],capture_output=True,check=True)
    self.assertIn(b'5,600 ms',p.stdout)
