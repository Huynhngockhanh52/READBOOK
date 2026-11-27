import json
import types
import unittest
from unittest import mock

import tests  # noqa: F401
from utils import llm
from utils.llm import (
    LlmError, QuotaError, cleanOutput, fillPrompt, findQuota, makeBackend,
    parseClaude, parseCodex,
)


class QuotaTest(unittest.TestCase):
    def testPlainLine(self):
        text = "ok\nERROR: You've hit your usage limit. Try again at 5pm\n"
        self.assertIn("usage limit", findQuota(text))

    def testJsonLine(self):
        line = json.dumps({"type": "error", "message": "Rate limit reached, resets at 17:30"})
        self.assertEqual(findQuota(line), "Rate limit reached, resets at 17:30")

    def testNoQuota(self):
        self.assertIsNone(findQuota("network error"))


class ParseTest(unittest.TestCase):
    def testCodexOk(self):
        out = "\n".join([
            json.dumps({"type": "thread.started", "thread_id": "t1"}),
            json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "A"}}),
            json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "B"}}),
        ])
        reply = parseCodex(out)
        self.assertEqual((reply.text, reply.sess_id), ("B", "t1"))

    def testCodexQuota(self):
        out = json.dumps({"type": "error", "message": "You've hit your usage limit"})
        with self.assertRaises(QuotaError):
            parseCodex(out)

    def testCodexError(self):
        out = json.dumps({"type": "turn.failed", "error": "boom"})
        with self.assertRaises(LlmError) as ctx:
            parseCodex(out)
        self.assertNotIsInstance(ctx.exception, QuotaError)

    def testClaude(self):
        reply = parseClaude(json.dumps({"result": "Xin chào", "session_id": "s1"}))
        self.assertEqual((reply.text, reply.sess_id), ("Xin chào", "s1"))
        bad = json.dumps({"is_error": True, "result": "Claude AI usage limit reached|1700"})
        with self.assertRaises(QuotaError):
            parseClaude(bad)


class TextTest(unittest.TestCase):
    def testClean(self):
        self.assertEqual(cleanOutput("```markdown\n# A\n```"), "# A")
        self.assertEqual(cleanOutput("```\nB\n```"), "B")
        code = "```python\nx = 1\n```"
        self.assertEqual(cleanOutput(code), code)
        two = "```\na\n```\n\ntext\n\n```\nb\n```"
        self.assertEqual(cleanOutput(two), two)

    def testPrompt(self):
        self.assertEqual(fillPrompt("P {CONTENT} E", "x"), "P x E")
        self.assertEqual(fillPrompt("P\n", "x"), "P\n\nx")


CODEX_OUT = "\n".join([
    json.dumps({"type": "thread.started", "thread_id": "t1"}),
    json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "VI"}}),
])
CLAUDE_OUT = json.dumps({"result": "VI", "session_id": "s1"})


class BackendTest(unittest.TestCase):
    """Tin đầu của hội thoại = prompt + nội dung; tin sau = mẫu follow + nội dung."""

    def talk(self, model, out):
        calls = []

        def fake(args, payload, cwd, timeout):
            calls.append((args, payload))
            return out

        with mock.patch.object(llm, "getExe", return_value="exe"), \
                mock.patch.object(llm, "runProc", fake):
            bk = makeBackend(model, "P<{CONTENT}>", follow="N<{CONTENT}>")
            bk.start()
            bk.send("a")
            bk.send("b")
            bk.start()  # chương mới -> hội thoại mới
            bk.send("c")
        return [p for _, p in calls], [a for a, _ in calls]

    def testCodex(self):
        sent, args = self.talk("codex", CODEX_OUT)
        self.assertEqual(sent, ["P<a>", "N<b>", "P<c>"])
        self.assertEqual(["resume" in a for a in args], [False, True, False])

    def testClaude(self):
        sent, args = self.talk("claude", CLAUDE_OUT)
        self.assertEqual(sent, ["P<a>", "N<b>", "P<c>"])
        self.assertEqual(["--resume" in a for a in args], [False, True, False])

    def testStateless(self):
        sent, args = self.talk("non-codex", CODEX_OUT)
        self.assertEqual(sent, ["P<a>", "P<b>", "P<c>"])
        self.assertFalse(any("resume" in a for a in args))

    def testGemini(self):
        sent = []

        class Chat:
            def send_message(self, msg):
                sent.append(msg)
                return types.SimpleNamespace(text="VI")

        env = types.SimpleNamespace(API_GEMINI_KEY="k", MODEL="m")
        with mock.patch("google.genai.Client") as client:
            client.return_value.chats.create.side_effect = lambda model: Chat()
            bk = makeBackend("gemini", "P<{CONTENT}>", follow="N<{CONTENT}>",
                             env=env, max_reqs=2)
            for c in "abc":
                bk.send(c)
        # max_reqs=2: chat thứ 2 mở ở lần gửi thứ 3, lại gửi kèm prompt.
        self.assertEqual(sent, ["P<a>", "N<b>", "P<c>"])
        self.assertEqual(client.return_value.chats.create.call_count, 2)


if __name__ == "__main__":
    unittest.main()
