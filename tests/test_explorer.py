import json,runpy,sys,types,unittest
from pathlib import Path
APP=Path(__file__).resolve().parents[1]/"script.addonexplorer/default.py"
class ExplorerTest(unittest.TestCase):
    def app(self, reply, choice=0):
        calls={}
        class Dialog:
            def select(self,title,items,*a,**kw):
                calls["items"]=items
                return choice
            def textviewer(self,title,message,*a,**kw): calls["details"]=message
            def ok(self,title,message,*a,**kw): calls["notice"]=message
            notification=ok
        def rpc(raw):
            calls["request"]=json.loads(raw)
            return json.dumps(reply)
        saved={name:sys.modules.get(name) for name in ("xbmc","xbmcgui")}
        sys.modules["xbmc"]=types.SimpleNamespace(executeJSONRPC=rpc)
        sys.modules["xbmcgui"]=types.SimpleNamespace(Dialog=Dialog)
        try: runpy.run_path(str(APP),run_name="__main__")
        finally:
            for k,v in saved.items():
                if v is None: sys.modules.pop(k,None)
                else: sys.modules[k]=v
        return calls
    def test_inventory_and_details(self):
        rows=[{"name":"Zeta","addonid":"z","enabled":True,"version":"2"},
              {"name":"[B]alpha","addonid":"script.alpha","enabled":False,"version":"1","summary":"[COLOR red]summary"}]
        c=self.app({"result":{"addons":rows}})
        self.assertEqual(c["request"]["method"],"Addons.GetAddons")
        self.assertEqual(c["request"]["params"]["installed"],True)
        self.assertEqual(c["request"]["params"]["enabled"],"all")
        self.assertIn("alpha",c["items"][0].lower())
        self.assertIn("disabled",c["items"][0].lower())
        self.assertIn("script.alpha",c["details"])
        self.assertNotIn("[B]",c["items"][0])
        self.assertNotIn("[COLOR red]",c["details"])
    def test_empty_inventory(self):
        self.assertIn("notice",self.app({"result":{"addons":[]}}))
    def test_rpc_error(self):
        self.assertIn("notice",self.app({"error":{"code":-1}}))
    def test_back_does_not_open_details(self):
        c=self.app({"result":{"addons":[{"name":"A","addonid":"a","enabled":True}]}},choice=-1)
        self.assertNotIn("details",c)
