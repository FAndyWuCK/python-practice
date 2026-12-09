"""web.py HTTP 處理的測試：格式錯誤的請求要回 400，不能讓例外中斷連線。"""
import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock

import test_web  # 重用匯入 web 的假 Ollama 設定
web = test_web.web


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), web.Handler)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def post(self, path, body, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            conn.request("POST", path, body=body, headers=headers or {})
            return conn.getresponse().status
        finally:
            conn.close()

    def test_invalid_json_returns_400(self):
        self.assertEqual(self.post("/", b"{not json"), 400)

    def test_missing_question_returns_400(self):
        self.assertEqual(self.post("/", b"{}"), 400)

    def test_missing_fields_on_solved_returns_400(self):
        self.assertEqual(self.post("/solved", b'{"question": "q"}'), 400)

    def test_missing_content_length_returns_400(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            conn.putrequest("POST", "/")
            conn.endheaders()
            self.assertEqual(conn.getresponse().status, 400)
        finally:
            conn.close()

    def test_valid_question_still_works(self):
        with mock.patch.object(web, "need_device", lambda q: []), \
             mock.patch.object(web, "ask", lambda q: ("好", ["n"])):
            body = json.dumps({"question": "手機當機"}).encode("utf-8")
            self.assertEqual(self.post("/", body), 200)


if __name__ == "__main__":
    unittest.main()
