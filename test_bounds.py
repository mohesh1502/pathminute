import hashlib, base64, json, os, subprocess, sys, unittest, tempfile
from pathlib import Path
from pathminute import regular, page, load, analyze
class Bounds(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.f=Path(tmp.name)/"sample"
    def test_exact_limit(self):
        self.f.write_bytes(b" "*2097152)
        self.assertEqual(len(regular(self.f)),2097152)
        self.f.write_bytes(b" "*2097153)
        self.assertRaises(ValueError,regular,self.f)
    def test_symlink(self):
        self.f.write_text("{}")
        link=self.f.with_name("alias")
        link.symlink_to(self.f)
        self.assertRaises(OSError,regular,link)
    def test_fifo(self):
        os.mkfifo(self.f)
        self.assertRaises(ValueError,regular,self.f)
    def test_invalid(self):
        for raw in [b"\xff",b"{",b"no",b"NaN",b"Infinity",b'{"a":1,"a":2}']:
            self.f.write_bytes(raw)
            self.assertRaises(ValueError,load,self.f)
    def test_missing(self):
        r=subprocess.run([sys.executable,"-B","pathminute.py",str(self.f)],capture_output=True,timeout=5)
        self.assertEqual(r.returncode,2)
        self.assertNotIn(b"Traceback",r.stderr)
        self.assertNotIn(str(self.f).encode(),r.stderr)
    def test_output(self):
        doc=json.loads(subprocess.check_output([sys.executable,"-B","pathminute.py","demo.json"],timeout=5))
        html=page(doc)
        css=html.split("<style>")[1].split("</style>")[0]
        self.assertIn("sha256-"+base64.b64encode(hashlib.sha256(css.encode()).digest()).decode(),html)
        self.assertNotIn("unsafe-inline",html)
    def test_graph_boundaries(self):
        task=lambda *parents:dict(ms=4,needs=list(parents))
        for graph in [{"a":task("b"),"b":task("a")},{"a":task(),"b":task("a","a")},{str(i):task() for i in range(2001)}]:
            self.assertRaises(ValueError,analyze,graph)
        for key in ["","\n","x"*121,"\ud800"]:
            self.assertRaises(ValueError,analyze,{key:task()})
