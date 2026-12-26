from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from fastapi.testclient import TestClient
import desk
import render_app


class RenderTests(TestCase):
    def setUp(self):
        self.enterContext(patch.dict("os.environ",{"FRONTEND_ORIGIN":"https://test-studio.vercel.app"}))
        for name, value in (("KEY",""), ("TEMPORARY",False), ("ORIGIN",desk.ORIGIN), ("OUT",desk.OUT),
                            ("CAP",desk.CAP), ("HOSTS",list(desk.HOSTS))):
            self.enterContext(patch.object(desk, name, value))
        self.host = "views-test.onrender.com"
        self.password = "a" * 30

    def test_missing_disk(self):
        desk.KEY = "test"
        with patch.object(Path,"is_mount",return_value=False):
            render_app.configure(self.host,self.password,Path("/var/data"))
        self.assertTrue(desk.TEMPORARY)
        self.assertEqual(desk.OUT,Path("/tmp/views-preview"))
        with patch.object(Path,"is_mount",return_value=True):
            render_app.configure(self.host,self.password,Path("/var/data"))
        self.assertFalse(desk.TEMPORARY)
        self.assertEqual(desk.OUT,Path("/var/data/newsroom"))

    def test_config(self):
        for host,pwd in [("example.com", self.password),(self.host,"short")]:
            with self.assertRaises(RuntimeError):
                render_app.configure(host,pwd,Path("/var/data"))
        expected = render_app.configure(self.host,self.password,Path("/var/data"))
        self.assertFalse(render_app.authenticated("",expected))
        self.assertFalse(render_app.authenticated("Basic invalid",expected))
        self.assertTrue(render_app.authenticated("Basic "+expected,expected))
        self.assertEqual(desk.ORIGIN,"https://test-studio.vercel.app")

    def test_private_preview(self):
        from fastapi import FastAPI
        with patch.object(desk,"app",FastAPI()), patch.dict("os.environ",{
            "STUDIO_PASSWORD":self.password, "RENDER_EXTERNAL_HOSTNAME":self.host}):
            app = render_app.build()
            with TestClient(app,base_url="https://"+self.host) as client:
                headers = {"Origin":desk.ORIGIN,"Access-Control-Request-Method":"POST",
                           "Access-Control-Request-Headers":"authorization,content-type"}
                res=client.options("/api/write",headers=headers)
                self.assertEqual(res.headers["access-control-allow-origin"],desk.ORIGIN)
                headers["Origin"]="https://untrusted.vercel.app"
                self.assertEqual(client.options("/api/write",headers=headers).status_code,400)
                self.assertEqual(client.get("/healthz").status_code,200)
                self.assertEqual(client.get("/api/desk").status_code,401)
                self.assertEqual(client.get("/api/desk", auth=("owner",self.password)).status_code,404)
