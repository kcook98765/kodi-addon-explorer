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
        rows=[{"name":"Zeta","addonid":"x.zeta","enabled":True,"type":"xbmc.gui.skin"},
              {"name":"Alpha","addonid":"x.alpha","enabled":False,"type":"xbmc.python.script","broken":False}]
        api=self.load({"result":{"addons":rows}},calls)
        got=api["_fetch_installed_addons"]()
        self.assertEqual([r["id"] for r in got],["x.alpha","x.zeta"])
        self.assertIs(got[0]["enabled"],False)
        self.assertEqual(got[0]["broken"],"")
        self.assertEqual([r["category"] for r in got], ["program", "skin"])
        self.assertNotIn("type", calls[0]["params"]["properties"])
        self.assertEqual(calls[0]["method"],"Addons.GetAddons")
        self.assertTrue(calls[0]["params"]["installed"])
        self.assertEqual(calls[0]["params"]["enabled"],"all")
    def test_filters_menu_preserves_search_and_clear_preserves_filters(self):
        api = self.load()
        chooser = iter([0, 1, 1, -1, 4])
        api["xbmcgui"].Dialog = lambda: types.SimpleNamespace(select=lambda *a, **k:next(chooser))
        window = api["Explorer"](items=[
            {"id":"x.alpha", "name":"Alpha", "category":"program", "enabled":True},
            {"id":"x.beta", "name":"Beta", "category":"skin", "enabled":False},
        ])
        window._refresh_list = lambda **kw: None
        window._query = 'beta'
        window.onClick(308)
        self.assertEqual((window._category, window._query), ('program', 'beta'))
        self.assertEqual(window._view, [])
        window.onClick(308)
        self.assertEqual(window._state, 'all')  # cancelled Status dialog
        window.onClick(301)
        self.assertEqual([row['id'] for row in window._view], ['x.alpha'])
        self.assertEqual(window._category, 'program')
        window._query = 'beta'
        window.onClick(308)
        self.assertEqual((window._category, window._query), ('all', 'beta'))
        self.assertEqual([row['id'] for row in window._view], ['x.beta'])

    def test_source_filter_combines_with_search(self):
        api = self.load()
        window = api["Explorer"](items=[
            {"id":"test.a", "name":"Sample A", "source":"stock"},
            {"id":"test.b", "name":"Sample B", "source":"official"},
            {"id":"test.c", "name":"Another", "source":"official"},
            {"id":"test.d", "name":"Sample D", "source":"third_party"},
        ])
        window._refresh_list = lambda **kw: None
        window._query = "sample"
        chosen = iter((2, -1, 3))
        api["xbmcgui"].Dialog = lambda: types.SimpleNamespace(select=lambda *a, **k:next(chosen))
        for expected in ("test.b", "test.b", "test.d"):
            window.onClick(302)
            self.assertEqual([r["id"] for r in window._view], [expected])

    def test_update_status_reads_only_kodi_listing(self):
        api = self.load()
        calls = []
        api["xbmcvfs"].listdir = lambda url: (calls.append(url) or [], [
            "addons://outdated/plugin.video.fixture", "update_all", "update_allowed",
            "invalid shell,()"])
        self.assertEqual(api["_available_updates"](), {"plugin.video.fixture"})
        self.assertEqual(calls, ["addons://outdated/"])
        api["xbmcvfs"].listdir = lambda url: ([], [])
        self.assertEqual(api["_available_updates"](), set())

    def test_management_uses_only_native_kodi_actions(self):
        api = self.load()
        window = api["Explorer"](items=[])
        calls = []
        api["xbmc"].executebuiltin = lambda *args: calls.append(args)
        window._reload_inventory = lambda ident: calls.append(("refresh", ident))
        window._manage({"id":"test.disabled","enabled":False})
        window._manage({"id":"bad),UpdateAddonRepos(","enabled":False})
        window._manage({"id":"test.installed","enabled":True},updates=True)
        self.assertEqual(calls, [
            ("EnableAddon(test.disabled)", True), ("refresh","test.disabled"),
            ("ActivateWindow(AddonBrowser,addons://outdated/,return)",)])
        self.assertEqual(window._restore_id, "test.installed")

    def test_specific_repository_and_top_level_status_compose(self):
        api = self.load()
        window = api["Explorer"](items=[
            {"id":"a", "source":"third_party", "origin":"repo.a", "enabled":True},
            {"id":"b", "source":"third_party", "origin":"repo.a", "enabled":False},
            {"id":"c", "source":"third_party", "origin":"repo.b", "enabled":False},
            {"id":"d", "source":"official", "origin":"repository.xbmc.org", "enabled":False},
            {"id":"repo.a", "name":"Sample Repository"},
        ])
        calls = []
        selections = iter((6, 2, 0))
        def select(title, choices, **kw):
            calls.append((title, choices))
            return next(selections)
        api["xbmcgui"].Dialog = lambda: types.SimpleNamespace(select=select)
        window._refresh_list = lambda **kwargs: None
        window.onClick(302)
        self.assertIn("Sample Repository (repo.a)", calls[0][1])
        self.assertEqual([row["id"] for row in window._view], ["a", "b"])
        window.onClick(309)
        self.assertEqual([row["id"] for row in window._view], ["b"])
        window.onClick(302)
        self.assertEqual([row["id"] for row in window._view], ["b", "c", "d"])

    def test_native_list_contains_all_rows_and_handles_empty_results(self):
        api = self.load()
        api["xbmcgui"].ListItem = lambda **kw: kw["label"]
        window = api["Explorer"](items=[{"id":f"test.{i:02d}"} for i in range(24)])
        from unittest.mock import Mock
        listing = Mock()
        listing.getSelectedPosition.return_value = 0
        window.getControl = lambda cid: listing
        window.setFocusId = Mock()
        window.getFocusId = lambda: 510
        window._render_preview = Mock()
        window.onInit()
        listing.addItems.assert_called_once_with([f"test.{i:02d}" for i in range(24)])
        window.setFocusId.assert_called_with(510)
        listing.getSelectedPosition.return_value = 18
        window.onAction(types.SimpleNamespace(getId=lambda: 4))
        self.assertEqual(window._selected()["id"], "test.18")
        window._query = 'no matches'
        window._apply_browser_options()
        listing.setVisible.assert_called_with(False)
        window.setFocusId.assert_called_with(302)
        self.assertIsNone(window._selected())

    def test_ok_focuses_inline_pane_and_back_restores_native_selection(self):
        from unittest.mock import Mock
        api = self.load()
        window = api["Explorer"](items=[{"id":f"addon.{i:02d}"} for i in range(20)])
        listing = Mock()
        listing.getSelectedPosition.return_value = 14
        window.getControl = lambda _: listing
        window.getFocusId = lambda: 214
        window.setFocusId = Mock()
        window._render_preview = Mock()
        window.onClick(510)
        window.setFocusId.assert_called_with(214)
        window.onAction(types.SimpleNamespace(getId=lambda: 92))
        self.assertEqual(window._selected()["id"], "addon.14")
        window.setFocusId.assert_called_with(510)

    def test_no_result_cannot_open_inline_pane(self):
        window = self.load()["Explorer"](items=[])
        window.onClick(510)
        self.assertIsNone(window._selected())

    def test_back_exits_the_browser(self):
        api = self.load()
        window = api["Explorer"](items=[])
        from unittest.mock import Mock
        window.close = Mock()
        window.getFocusId = lambda: 510
        window.onAction(types.SimpleNamespace(getId=lambda: 92))
        window.close.assert_called_once_with()

    def test_details_put_main_information_and_support_together(self):
        api = self.load()
        body = api["_details_text"]({"description":"Full description", "author":"Example",
                                     "deprecated":True, "disclaimer":"Example notice"},
                                    {"license":"MIT", "dependencies":["xbmc.python (3.0)"]})
        for value in ("Full description", "Example notice", "deprecated", "Developer: Example",
                      "License: MIT", "xbmc.python (3.0)"):
            self.assertIn(value, body)

    def test_dependency_api_normalizes_optional_and_deduplicates(self):
        api = self.load({"result":{"addons":[
            {"addonid":"plugin.app", "dependencies":[
                {"addonid":"module.a", "optional":True},
                {"addonid":"module.a", "version":"1.2.0", "optional":False},
                {"addonid":"module.b", "optional":True}, {}, "junk"
            ]},
            {"addonid":"module.a", "dependencies":[]},
            {"addonid":"module.b"}
        ]}})
        records = {r["id"]:r for r in api["_fetch_installed_addons"]()}
        self.assertEqual(records["plugin.app"]["dependencies"],
                         [("module.a", "1.2.0", False), ("module.b", "", True)])
        self.assertEqual(records["module.a"]["dependencies"], [])
        self.assertIsNone(records["module.b"]["dependencies"])

    def test_reverse_dependencies_include_hidden_and_disabled_rows(self):
        window = self.load()["Explorer"](items=[
            {"id":"module.base", "name":"Base", "dependencies":[]},
            {"id":"plugin.hidden", "name":"Hidden User", "enabled":False,
             "dependencies":[("module.base", "1.0", True)]},
            {"id":"plugin.shown", "name":"Visible User", "enabled":True,
             "dependencies":[("module.base", "1.0", False)]},
        ])
        window._view = [window._view[0]]
        required, used = window._relationships(window._view[0], preview=True)
        self.assertEqual(required, "None declared")
        self.assertEqual(used, "Visible User\nHidden User (optional)")

    def test_preview_bounds_relationships_and_reports_missing_data(self):
        api = self.load()
        row = {"dependencies":[(x, "", False) for x in ("mod.a", "mod.b", "mod.c")]}
        full, used = api["_dependency_text"](row, {}, (), False)
        self.assertIn("mod.c", full)
        self.assertIn("did not report", used)
        self.assertEqual(api["_dependency_text"](row, {}, (), False, preview=True),
                         ("mod.a\n+2 more in Details", "Not fully known"))
        self.assertEqual(api["_dependency_text"]({}, {}, (), False, preview=True)[0],
                         "Not reported by Kodi")

    def test_search_cancel_keeps_query(self):
        api = self.load()
        api["xbmc"].Keyboard = lambda *a: types.SimpleNamespace(doModal=lambda:None, isConfirmed=lambda:False)
        window = api["Explorer"](items=[])
        window._query = 'keep me'
        window.onClick(300)
        self.assertEqual(window._query, 'keep me')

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
                         {"200","201","202","203","204","205","206","207","208","209","210","211","212","213","214","215","216","217","218","219","220","221","222","308","309","300","301","302","510","516"})
        listing=root.find(".//control[@id='510']")
        self.assertEqual(listing.get("type"),"list")
        self.assertEqual(listing.findtext("onleft"),"302")
        self.assertEqual(root.findtext(".//control[@id='213']/pagecontrol"), "214")
        self.assertEqual(root.findtext(".//control[@id='214']/onleft"), "510")
        self.assertEqual(root.findtext(".//control[@id='214']/onright"), "215")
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
    def test_inline_screenshot_prefers_manifest_without_opening_readme(self):
        api = self.load()
        pick = api["_local_screenshots"]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p/"first.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"fixture")
            (p/"second.jpg").write_bytes(b"\xff\xd8\xfffixture")
            with patch.dict(pick.__globals__, {"read_local_doc":lambda *a, **k:self.fail("unnecessary README read")}):
                found = pick(d, {"screenshots":["https://example.invalid/remote.png",
                                                "missing.png", "first.png", "second.jpg"]}, limit=1)
            self.assertEqual(found, [("Screenshot", str(p/"first.png"))])

    def test_local_screenshot_fallback_skips_unsafe_and_deduplicates(self):
        pick = self.load()["_local_screenshots"]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p/"ok.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"fixture")
            (p/"README.md").write_text("![remote](https://example.invalid/a.png)\n"
                                       "![escaping](../a.png)\n![Example](ok.png)\n"
                                       "![also](ok.png)\n")
            self.assertEqual(pick(d, {}, limit=1), [("Example", str(p/"ok.png"))])
            self.assertEqual(pick(d, {"screenshots":["ok.png"]}), [("Screenshot", str(p/"ok.png"))])
            self.assertEqual(pick("", {"screenshots":["ok.png"]}), [])

    def test_public_targets_are_strict_and_canonical(self):
        import public_targets as m
        self.assertEqual(m.github_repo("https://github.com/xbmc/xbmc.git"),("xbmc","xbmc"))
        for u in ("https://github.com.evil.invalid/a/b","http://github.com/a/b","https://github.com/a/..","https://github.com/a/%2F","https://user@github.com/a/b","https://github.com/a/b/extra"):
            self.assertIsNone(m.github_repo(u))
        self.assertEqual(m.youtube_id("https://youtu.be/dQw4w9WgXcQ?si=abc"),"dQw4w9WgXcQ")
        self.assertEqual(m.youtube_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ"),"dQw4w9WgXcQ")
        for u in ("https://youtube.com/watch-extra?v=dQw4w9WgXcQ","https://youtube.com/watch?v=dQw4w9WgXcQ&v=dQw4w9WgXcQ","plugin://plugin.video.youtube/play/?video_id=dQw4w9WgXcQ","https://youtube.com/watch?v=dQw4w9WgXcQ&list=playlist"):
            self.assertIsNone(m.youtube_id(u))
    def test_github_version_default_choice_and_no_authorization_header(self):
        import base64,io
        import remote_readme as m
        from urllib.error import HTTPError
        class Response(io.BytesIO):
            def geturl(self): return self.url
        class Opener:
            def __init__(self): self.urls=[]
            def open(self,req,timeout):
                self.urls.append(req.full_url)
                self.assert_no_token(req)
                if "?ref=" in req.full_url:
                    raise HTTPError(req.full_url,404,"not found",None,None)
                msg=json.dumps(dict(type="file",encoding="base64",size=2,content=base64.b64encode(b"OK").decode()))
                r=Response(msg.encode());r.url=req.full_url;return r
            @staticmethod
            def assert_no_token(req):
                assert not req.has_header("Authorization")
        o=Opener()
        self.assertIsNone(m.readme_at_version("https://github.com/xbmc/xbmc","1.0",opener=o))
        self.assertEqual(len(o.urls),2)
        self.assertTrue(all("ref=" in u for u in o.urls))
        self.assertEqual(m.readme_at_version("https://github.com/xbmc/xbmc","1.0",default=True,opener=o),("OK",None))
        self.assertEqual(o.urls[-1],"https://api.github.com/repos/xbmc/xbmc/readme")
    def test_github_declines_redirect_responses(self):
        import io,remote_readme as m
        class Response(io.BytesIO):
            def geturl(self): return "https://unrelated.invalid/elsewhere"
        class Opener:
            def open(self,req,timeout): return Response(b"{}")
        with self.assertRaises(m.ReadmeError):
            m.readme_at_version("https://github.com/xbmc/xbmc","1.0",opener=Opener())
    def test_tutorial_targets_are_confined(self):
        import tutorials as m
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"a.mp4").write_bytes(bytes(4)+b"ftyp"+bytes(8))
            self.assertEqual(m.tutorial_target(d,"a.mp4"),("local",str(p/"a.mp4")))
            for u in ("../a.mp4","https://example.invalid/a.mp4","smb://host/a.mp4","plugin://malicious/anything"):
                self.assertIsNone(m.tutorial_target(d,u))
            self.assertEqual(m.tutorial_target(d,"https://youtu.be/dQw4w9WgXcQ"),
                             ("youtube","plugin://plugin.video.youtube/play/?video_id=dQw4w9WgXcQ"))
    def test_online_consent_is_required_before_lookup(self):
        api=self.load()
        lookup=api["_online_readme"]
        class Dialog:
            def yesno(self,*args): return False
        def unexpected(*args,**kwargs):
            self.fail("A declined consent must not reach the transport")
        with patch.dict(lookup.__globals__,{"_manifest_info":lambda row:{"source":"https://github.com/xbmc/xbmc"},"readme_at_version":unexpected}):
            lookup({"id":"a","version":"21.3-Omega"},Dialog())
    def test_youtube_requires_installed_enabled_provider(self):
        self.assertFalse(self.load({"error":{"code":-1}})["_youtube_ready"]())
        self.assertFalse(self.load({"result":{"addon":{"enabled":False}}})["_youtube_ready"]())
        self.assertTrue(self.load({"result":{"addon":{"enabled":True}}})["_youtube_ready"]())
