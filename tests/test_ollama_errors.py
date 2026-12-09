"""Ollama 沒開或太慢時：post() 要丟 OllamaError、伺服器要回 503（不能卡死或中斷連線）。"""
import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock
from urllib.error import URLError

import test_web
web = test_web.web


class PostErrorTest(unittest.TestCase):
    def test_connection_refused_raises_ollama_error(self):
        with mock.patch.object(web, "urlopen", side_effect=URLError("refused")):
            with self.assertRaises(web.OllamaError):
                web.post("embed", {})

    def test_timeout_raises_ollama_error(self):
        with mock.patch.object(web, "urlopen", side_effect=TimeoutError()):
            with self.assertRaises(web.OllamaError):
                web.post("generate", {})

    def test_post_passes_a_timeout(self):
        captured = {}

        def fake(url, data=None, timeout=None):
            captured["timeout"] = timeout
            return test_web.FakeResponse({"ok": 1})

        with mock.patch.object(web, "urlopen", fake):
            web.post("generate", {})
        self.assertIsNotNone(captured["timeout"])


class Server503Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), web.Handler)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_ollama_down_returns_503_with_frontend_shape(self):
        def boom(q):
            raise web.OllamaError("down")

        with mock.patch.object(web, "need_device", boom):
            conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
            conn.request("POST", "/ask", body=json.dumps({"question": "手機當機"}).encode())
            resp = conn.getresponse()
            body = json.loads(resp.read())
            conn.close()
        self.assertEqual(resp.status, 503)
        self.assertIn("Ollama", body["answer"])
        self.assertEqual(body["sources"], [])
        self.assertEqual(body["choices"], [])


if __name__ == "__main__":
    unittest.main()
