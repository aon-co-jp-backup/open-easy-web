import unittest
from unittest.mock import patch
import tomllib
from pathlib import Path
import gateway as g


class TestGateway(unittest.TestCase):
    def setUp(self):
        g.awake = True
        g.active = 0
        g.last = 0

    @patch.object(g, "control")
    @patch.object(g.time, "monotonic")
    def test_idle(self, clock, control):
        clock.return_value = 599.99
        g.expire()
        control.assert_not_called()
        clock.return_value = 600
        g.active = 1
        g.expire()
        control.assert_not_called()
        g.active = 0
        g.expire()
        g.expire()
        control.assert_called_once_with("stop")

    @patch.object(g, "request", return_value=(200, "application/json", b"{}"))
    @patch.object(g, "control")
    @patch.object(g, "ready", side_effect=[False, True, True])
    def test_first_input_and_reuse(self, ready, control, request):
        for _ in range(2):
            g.convert("/ime/api/aruaru_ime.Ime/Key", b"{}", "local")
        control.assert_called_once_with("start")
        self.assertEqual(request.call_count, 2)
        self.assertEqual(g.active, 0)
        self.assertGreater(g.last, 0)

    def test_preserve_handlers(self):
        raw = b"""<script>(()=>{
const post=(p,b)=>fetch(BASE+p,{});
t.addEventListener("keydown",handler);
t.addEventListener("beforeinput",mobile);
fetch(BASE+HEALTH).then(old);
})();</script>"""
        html = g.page(raw).decode()
        for word in ("keydown", "beforeinput", "起動中", "Starting aruaru-IME"):
            self.assertIn(word, html)
        self.assertNotIn("then(old)", html)

    def test_download_route(self):
        routes = tomllib.loads(Path("routes.toml").read_text())["domain"]
        addresses = {r["path_prefix"]:r["backend_addr"] for r in routes}
        self.assertEqual(addresses["/ime/download"], "127.0.0.1:8080")
        self.assertEqual(addresses["/ime"], "127.0.0.1:14660")
