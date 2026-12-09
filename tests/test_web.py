"""web.py 的特性測試（記錄現有行為）。不需要 Ollama。
執行：在專案最上層 python -m unittest discover -s tests -v
"""
import io
import json
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, ROOT)


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def read(self):
        return self.payload


def fake_urlopen(url, data=None, *args, **kwargs):
    body = json.loads(data)
    count = len(body["input"]) if isinstance(body.get("input"), list) else 1
    return FakeResponse({"embeddings": [[1.0, 0.0]] * count})


with mock.patch("urllib.request.urlopen", fake_urlopen):
    import web  # 匯入時會呼叫 embed，這裡用假的回應取代


class ModelOkTest(unittest.TestCase):
    def test_note_without_model_is_ok(self):
        self.assertTrue(web.model_ok("手機 觸控失靈先重開機", "手機觸控不靈"))

    def test_model_note_requires_model_in_question(self):
        self.assertFalse(web.model_ok("手機 iPhone 14 專用做法", "手機觸控不靈"))
        self.assertTrue(web.model_ok("手機 iPhone 14 專用做法", "我的iphone14觸控不靈"))

    def test_asus_rog(self):
        self.assertFalse(web.model_ok("筆電 ASUS ROG 風扇", "筆電風扇很吵"))
        self.assertTrue(web.model_ok("筆電 ASUS ROG 風扇", "ASUS ROG 筆電風扇很吵"))


class ScoreTest(unittest.TestCase):
    def test_dot_product(self):
        self.assertEqual(web.score([1, 2], [3, 4]), 11)

    def test_empty(self):
        self.assertEqual(web.score([], []), 0)


class AskTest(unittest.TestCase):
    NOTES = ["手機 重開機可解決當機", "筆電 進水要立刻關機", "桌機 檢查電源線"]

    def run_ask(self, question, answer, sims=(0.9, 0.9, 0.9)):
        unknown = []

        def fake_post(path, data):
            if path == "embed":
                return {"embeddings": [[1.0, 0.0]]}
            return {"response": answer}

        scores = iter(sims)
        with mock.patch.object(web, "lines", self.NOTES), \
             mock.patch.object(web, "vectors", [[0.0]] * 3), \
             mock.patch.object(web, "post", fake_post), \
             mock.patch.object(web, "score", lambda a, b: next(scores)), \
             mock.patch.object(web, "log_unknown", unknown.append):
            return web.ask(question), unknown

    def test_device_filter_keeps_same_device_only(self):
        (ans, sources), _ = self.run_ask("筆電進水怎麼辦", "請關機")
        self.assertEqual(sources, ["筆電 進水要立刻關機"])

    def test_below_threshold_is_unknown(self):
        (ans, sources), unknown = self.run_ask("手機當機", "x", sims=(0.1, 0.1, 0.1))
        self.assertEqual((ans, sources), ("不知道。", []))
        self.assertEqual(unknown, ["手機當機"])

    def test_model_says_unknown_is_logged(self):
        (ans, sources), unknown = self.run_ask("手機當機", "不知道")
        self.assertEqual(sources, [])
        self.assertEqual(unknown, ["手機當機"])

    def test_prompt_leak_blocked_by_label(self):
        (ans, sources), _ = self.run_ask("手機當機", "筆記：手機 重開機可解決當機")
        self.assertEqual((ans, sources), ("不知道。", []))

    def test_prompt_leak_blocked_by_copying_two_notes(self):
        (ans, sources), _ = self.run_ask("當機", "手機 重開機可解決當機\n筆電 進水要立刻關機")
        self.assertEqual((ans, sources), ("不知道。", []))


class NeedDeviceTest(unittest.TestCase):
    def check(self, question, response):
        with mock.patch.object(web, "post", lambda p, d: {"response": response}):
            return web.need_device(question)

    def test_device_in_question(self):
        self.assertEqual(self.check("手機壞了", "x"), [])

    def test_model_judges_device_known(self):
        self.assertEqual(self.check("iPhone 壞了", "可判斷"), [])

    def test_computer_asks_laptop_or_desktop(self):
        self.assertEqual(self.check("電腦壞了", "請問"), ["筆電", "桌機"])

    def test_unknown_device_asks_all(self):
        self.assertEqual(self.check("設備壞了", "請問"), ["手機", "筆電", "桌機"])


if __name__ == "__main__":
    unittest.main()
