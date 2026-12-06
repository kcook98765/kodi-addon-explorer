import json,runpy,sys,tempfile,types,unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"script.addonexplorer"))
from unittest.mock import patch
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]/"script.addonexplorer"
class ExplorerTest(unittest.TestCase):
    def load(self,reply=None, calls=None):
        def rpc(body):
            if calls is not None: calls.append(json.loads(body))
            return json.dumps(reply)
        mods={"xbmc":types.SimpleNamespace(executeJSONRPC=rpc),
              "xbmcaddon":types.SimpleNamespace(Addon=lambda:types.SimpleNamespace(getAddonInfo=lambda _:str(ROOT))),
              "xbmcgui":types.SimpleNamespace(WindowXML=object,WindowXMLDialog=object),
              "xbmcvfs":types.SimpleNamespace(translatePath=lambda p:p)}
        with patch.dict(sys.modules,mods), patch.object(sys,"path",[str(ROOT)]+sys.path):
            return runpy.run_path(str(ROOT/"default.py"))
    def test_real_rpc_shape_and_disabled(self):
        calls=[]
        rows=[{"name":"Zeta","addonid":"x.zeta","enabled":True},
              {"name":"Alpha","addonid":"x.alpha","enabled":False}]
        api=self.load({"result":{"addons":rows}},calls)
        got=api["_fetch_installed_addons"]()
        self.assertEqual([r["id"] for r in got],["x.alpha","x.zeta"])
        self.assertIs(got[0]["enabled"],False)
        self.assertEqual(calls[0]["method"],"Addons.GetAddons")
        self.assertTrue(calls[0]["params"]["installed"])
        self.assertEqual(calls[0]["params"]["enabled"],"all")
    def test_rpc_error(self):
        self.assertEqual(self.load({"error":{"code":-1}})["_fetch_installed_addons"](),[])
    def test_id_and_title_filter(self):
        api=self.load()
        rows=[{"id":"script.alpha","name":"Alpha"},{"id":"script.b","name":"Bravo"}]
        self.assertEqual(api["filter_rows"](rows,"SCRIPT.A"),rows[:1])
        self.assertEqual(api["filter_rows"](rows,"BRAV"),rows[1:])
        self.assertEqual(api["filter_rows"](rows,"nothing"),[])
    def test_markup_and_bounded_local_read(self):
        api=self.load()
        self.assertEqual(api["clean"]("[B]unsafe[/B]"),"(B)unsafe(/B)")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"README.md").write_bytes(b"[B]"+b"z"*66000)
            text,truncated=api["read_local_doc"](d)
            self.assertTrue(truncated)
            self.assertEqual(len(text),65536)
            self.assertTrue(text.startswith("(B)"))
    def test_escaping_symlink_ignored(self):
        api=self.load()
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); inner=p/"addon"; inner.mkdir()
            outside=p/"private.txt"; outside.write_text("outside")
            (inner/"README.md").symlink_to(outside)
            (inner/"HELP.txt").write_text("inside")
            self.assertEqual(api["read_local_doc"](str(inner)),("inside",False))
            (inner/"HELP.txt").unlink()
            self.assertEqual(api["read_local_doc"](str(inner)),(None,None))
    def test_xml_control_contract(self):
        root=ET.parse(ROOT/"resources/skins/Default/720p/Explorer.xml").getroot()
        self.assertEqual(root.findtext("defaultcontrol"),"510")
        self.assertEqual({c.attrib["id"] for c in root.findall(".//control") if "id" in c.attrib},
                         {"200","201","300","301","302","303","304","305","306","307","510","511","512","513","514","515"})
    def test_declared_metadata_only(self):
        api=self.load()
        xml=b"""<addon id="test.addon" provider-name="[B] A developer">
          <requires><import addon="xbmc.python" version="3.0.0"/></requires>
          <extension point="xbmc.addon.metadata"><summary>Not a license</summary>
            <license>MIT</license><website>https://example.invalid</website>
            <forum>https://example.invalid/discuss</forum></extension></addon>"""
        m=api["parse_metadata"](xml,"test.addon")
        self.assertEqual(m["provider"],"(B) A developer")
        self.assertEqual(m["license"],"MIT")
        self.assertEqual(m["dependencies"],["xbmc.python (3.0.0)"])
        self.assertEqual(m["forum"],"https://example.invalid/discuss")
        self.assertIsNone(m["source"])
        self.assertEqual(api["parse_metadata"](xml,"other.addon"),{})
    def test_rejects_unsafe_or_oversized_manifests(self):
        p=self.load()["parse_metadata"]
        self.assertEqual(p(b'<!DOCTYPE addon [<!ENTITY x "a">]><addon id="x"/>',"x"),{})
        self.assertEqual(p(b"x"*65537,"x"),{})
        self.assertEqual(p('<addon id="x"/>'.encode('utf-16'),"x"),{})
        self.assertEqual(p(b"<addon","x"),{})
    def test_rejects_nonlocal_paths(self):
        p=self.load()["_installed_path"]
        self.assertEqual(p({"id":"x","path":"smb://nas/other"}),"")
        self.assertEqual(p({"id":"x","path":"//nas/other"}),"")
    def test_markdown_sections_preserve_intro_and_do_not_render_markup(self):
        import docs_reader as m
        sample = "Preface\n# Overview\n**bold** [label](https://example.invalid) [COLOR red]x\n```\n# code\n[hidden](no)\n```\n## More\n- keep"
        out = m.sections(sample)
        self.assertEqual([s[0] for s in out], ["Introduction","Overview","More"])
        self.assertIn("Preface",out[0][1])
        self.assertIn("bold label (COLOR red)x",out[1][1])
        self.assertIn("# code",out[1][1])
        self.assertEqual(m.references(sample),[("link","label","https://example.invalid")])
    def test_references_and_image_bounds(self):
        import docs_reader as m
        self.assertEqual(m.references("![sample](a.jpg) [video](https://youtu.be/abc)"),
                         [("image","sample","a.jpg"),("link","video","https://youtu.be/abc")])
        self.assertEqual(len(m.references("\n".join(f"[x](x{i})" for i in range(60)))),40)
    def test_confined_media(self):
        import local_media as m
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"img.jpg").write_bytes(bytes([255,216,255])+b"dummy")
            (p/"non-image.jpg").write_bytes(b"not image")
            self.assertEqual(m.resolve_image(d,"img.jpg"),str(p/"img.jpg"))
            for target in ("../image.jpg","smb://server/img.jpg","//host/img.jpg","non-image.jpg","image.svg"):
                self.assertIsNone(m.resolve_image(d,target))
