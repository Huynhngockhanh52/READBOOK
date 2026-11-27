"""Gọi model AI: codex / claude CLI, Gemini API.

- stateful (codex, claude, gemini): tin nhắn đầu của hội thoại là prompt +
  nội dung; các tin sau dùng mẫu ngắn `follow` + nội dung.
- stateless (non-codex, non-claude): lần gửi nào cũng là prompt + nội dung.

CLI chạy trong một thư mục tạm ngoài project để Claude/Codex không tự nạp
CLAUDE.md hay file hướng dẫn của project vào hội thoại.
Hết quota -> QuotaError (chỉ xét khi lệnh lỗi, không xét nội dung dịch).
Thiếu CLI, thiếu API key -> SetupError: dừng cả bước, không tính là lỗi chương.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

from utils.chunk import splitMd
from utils.console import fmtChars, fmtTime


MODELS = ("codex", "claude", "gemini", "non-codex", "non-claude")
STATELESS = {"non-codex", "non-claude"}
CONTENT_TAG = "{CONTENT}"
RETRIES = 3  # Gemini: số lần thử lại khi lỗi mạng hoặc trả về rỗng
QUOTA_WORDS = (
    "usage limit",
    "quota exceeded",
    "rate limit",
    "rate_limit",
    "limit reached",
    "try again after",
    "retry after",
    "resets at",
    "resource_exhausted",
    "too many requests",
    "http 429",
    "status 429",
)


class LlmError(RuntimeError):
    """Model không trả được kết quả dùng được."""

    def __init__(self, msg: str, detail: str = "") -> None:
        super().__init__(msg)
        self.detail = detail


class QuotaError(LlmError):
    """Hết quota / bị giới hạn lượt dùng. msg là dòng thông báo gốc."""


class SetupError(LlmError):
    """Chưa cài CLI, thiếu API key...: lỗi cài đặt, dừng cả bước."""


@dataclass(frozen=True)
class LlmOpt:
    """Tùy chọn gọi model của một bước (dịch, tóm tắt, tạo slide)."""

    model: str
    prompt: str
    follow: str = CONTENT_TAG  # mẫu cho tin nhắn thứ 2 trở đi trong cùng hội thoại
    limit: int = 120_000
    timeout: int = 1800
    env: object | None = None
    max_reqs: int = 5
    delay: float = 0.0
    verbose: bool = False


@dataclass(frozen=True)
class Reply:
    text: str
    sess_id: str | None = None


def llmDir() -> Path:
    path = Path(tempfile.gettempdir()) / "readbook_llm"
    path.mkdir(parents=True, exist_ok=True)
    return path


def findQuota(text: str) -> str | None:
    """Dòng đầu tiên nói về hết quota; dòng JSON thì lấy phần message."""
    for line in text.splitlines():
        low = line.lower()
        if not any(w in low for w in QUOTA_WORDS):
            continue
        msg = line.strip()
        try:
            obj = json.loads(msg)
        except json.JSONDecodeError:
            obj = None
        if isinstance(obj, dict):
            val = obj.get("message") or obj.get("error") or obj.get("result")
            if isinstance(val, dict):
                val = val.get("message") or json.dumps(val, ensure_ascii=False)
            if val:
                msg = str(val).strip()
        return msg[:300]
    return None


def lastLine(text: str) -> str:
    lines = [s.strip() for s in text.splitlines() if s.strip()]
    return lines[-1][:300] if lines else ""


def cleanOutput(text: str) -> str:
    """Bỏ khối ```markdown bọc ngoài nếu model trả về như vậy.

    Chỉ bỏ khi cả câu trả lời là đúng một khối; nếu bên trong còn ``` khác
    (bản dịch mở đầu và kết thúc bằng code) thì giữ nguyên.
    """
    result = text.strip()
    if result.startswith("```") and result.endswith("```"):
        first, _, rest = result.partition("\n")
        body = rest[:-3]
        lang = first.strip("`").strip().lower()
        if lang in {"", "markdown", "md"} and "```" not in body:
            result = body.strip()
    return result


def fillPrompt(prompt: str, content: str, tag: str = CONTENT_TAG) -> str:
    if tag in prompt:
        return prompt.replace(tag, content)
    return f"{prompt.rstrip()}\n\n{content.lstrip()}"


def getExe(name: str) -> str:
    exe = shutil.which(name)
    if exe is None:
        raise SetupError(f"Không tìm thấy lệnh {name!r} trong PATH. Hãy cài và đăng nhập CLI.")
    return exe


def runProc(args: Sequence[str], payload: str, cwd: Path, timeout: int) -> str:
    """Chạy CLI, gửi payload qua stdin, trả về stdout."""
    name = Path(args[0]).stem
    try:
        res = subprocess.run(
            list(args),
            input=payload,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            cwd=str(cwd),
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise LlmError(f"{name} quá thời gian {timeout}s") from exc
    except OSError as exc:
        raise LlmError(f"Không chạy được {name}: {exc}") from exc
    if res.returncode != 0:
        both = f"{res.stderr}\n{res.stdout}"
        quota = findQuota(both)
        if quota:
            raise QuotaError(quota, both[-4000:])
        detail = res.stderr.strip() or res.stdout.strip()
        msg = f"{name} exited {res.returncode}: {lastLine(detail)}"
        raise LlmError(msg, detail[-4000:])
    return res.stdout


def toError(text: str, name: str) -> LlmError:
    """Lỗi model báo về: hết quota -> QuotaError, còn lại LlmError."""
    quota = findQuota(text)
    if quota:
        return QuotaError(quota, text)
    return LlmError(f"{name} lỗi: {lastLine(text)}", text)


def parseCodex(stdout: str) -> Reply:
    """Đọc output --json của codex exec: lấy agent_message cuối và thread_id."""
    sess_id: str | None = None
    texts: list[str] = []
    errors: list[str] = []
    for raw in stdout.splitlines():
        try:
            event = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        kind = event.get("type")
        if kind == "thread.started":
            sess_id = event.get("thread_id") or sess_id
        elif kind == "item.completed":
            item = event.get("item") or {}
            if item.get("type") == "agent_message" and item.get("text"):
                texts.append(str(item["text"]))
            elif item.get("type") == "error" and item.get("message"):
                errors.append(str(item["message"]))
        elif kind in {"error", "turn.failed"}:
            err = event.get("message") or event.get("error")
            if err:
                errors.append(str(err))
    text = cleanOutput(texts[-1] if texts else "")
    if not text and errors:
        raise toError("\n".join(errors), "codex")
    return Reply(text=text, sess_id=sess_id)


def parseClaude(stdout: str) -> Reply:
    """Đọc output --output-format json của claude -p."""
    data: dict | None = None
    for raw in [stdout.strip(), *reversed(stdout.strip().splitlines())]:
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            data = obj
            break
    if data is None:
        raise LlmError(f"Không đọc được JSON của claude: {lastLine(stdout)}", stdout[-4000:])
    if data.get("is_error") is True:
        raise toError(str(data.get("result") or data), "claude")
    sess_id = str(data["session_id"]) if data.get("session_id") else None
    return Reply(text=cleanOutput(str(data.get("result") or "")), sess_id=sess_id)


class Backend(ABC):
    """Một hội thoại với model. start() mở hội thoại mới (không gọi model)."""

    def __init__(self, prompt: str, follow: str) -> None:
        self.prompt = prompt
        self.follow = follow

    @abstractmethod
    def start(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def send(self, content: str) -> str:
        raise NotImplementedError


class CliBackend(Backend):
    """codex / claude chạy qua CLI; hội thoại nối tiếp bằng mã sess_id."""

    name = ""
    parse: Callable[[str], Reply]

    def __init__(self, prompt: str, follow: str, timeout: int, stateful: bool) -> None:
        super().__init__(prompt, follow)
        self.timeout = timeout
        self.cwd = llmDir()
        self.exe = getExe(self.name)
        self.stateful = stateful
        self.sess_id: str | None = None

    @abstractmethod
    def args(self, sess_id: str | None) -> list[str]:
        """Lệnh CLI; có sess_id thì nối tiếp hội thoại đó."""

    def start(self) -> None:
        self.sess_id = None

    def send(self, content: str) -> str:
        sess_id = self.sess_id if self.stateful else None
        tpl = self.follow if sess_id else self.prompt
        out = runProc(self.args(sess_id), fillPrompt(tpl, content), self.cwd, self.timeout)
        reply = self.parse(out)
        if self.stateful:
            # Không có mã hội thoại thì lần sau mở hội thoại mới (gửi lại prompt).
            self.sess_id = reply.sess_id or sess_id
        if not reply.text:
            raise LlmError(f"{self.name} trả về nội dung rỗng.")
        return reply.text


class CodexCli(CliBackend):
    name = "codex"
    parse = staticmethod(parseCodex)

    def args(self, sess_id: str | None) -> list[str]:
        if sess_id:
            return [self.exe, "exec", "resume", "--json",
                    "--skip-git-repo-check", sess_id, "-"]
        return [self.exe, "exec", "--json", "--color", "never",
                "--skip-git-repo-check", "-"]


class ClaudeCli(CliBackend):
    name = "claude"
    parse = staticmethod(parseClaude)

    def args(self, sess_id: str | None) -> list[str]:
        resume = ["--resume", sess_id] if sess_id else []
        return [self.exe, "-p", "--output-format", "json", *resume]


def envValue(env: object, *names: str) -> object | None:
    for n in names:
        val = getattr(env, n, None)
        if val not in (None, ""):
            return val
    return None


class GeminiApi(Backend):
    """Chat Gemini; mở chat mới sau mỗi max_reqs lần gửi để chat không quá dài."""

    def __init__(self, prompt: str, follow: str, timeout: int, env: object,
                 max_reqs: int, delay: float) -> None:
        super().__init__(prompt, follow)
        api_key = envValue(env, "API_GEMINI_KEY", "GEMINI_API_KEY")
        self.model = envValue(env, "MODEL_31_PRE", "MODEL_35", "MODEL")
        api_url = envValue(env, "API_GEMINI_URL", "GEMINI_API_URL", "API_ENDPOINT")
        if not api_key or not self.model:
            raise SetupError("config/env.py thiếu API_GEMINI_KEY hoặc MODEL.")
        self.max_reqs = max_reqs
        self.delay = delay
        self.req_num = 0
        self.chat: object | None = None
        try:
            from google import genai
        except ImportError as exc:
            raise SetupError("Thiếu gói google-genai: pip install google-genai") from exc
        opts: dict[str, object] = {"timeout": timeout * 1000}
        if api_url:
            opts["base_url"] = str(api_url)
        try:
            self.client = genai.Client(api_key=str(api_key), http_options=opts)
        except Exception as exc:
            raise SetupError(f"Không khởi tạo được Gemini client: {exc}") from exc

    def ask(self, message: str) -> str:
        last: Exception | None = None
        for n in range(1, RETRIES + 1):
            if self.delay:
                time.sleep(self.delay)
            try:
                text = cleanOutput(str(self.chat.send_message(message).text or ""))
            except Exception as exc:
                quota = findQuota(str(exc))
                if quota:
                    raise QuotaError(quota, str(exc)) from exc
                last = exc
            else:
                if text:
                    return text
                last = LlmError("Gemini trả về nội dung rỗng.")
            if n < RETRIES:
                time.sleep(min(2 ** (n - 1), 8))
        raise LlmError(f"Gemini lỗi: {last}")

    def start(self) -> None:
        self.chat = None

    def send(self, content: str) -> str:
        fresh = self.chat is None or self.req_num >= self.max_reqs
        if fresh:
            try:
                self.chat = self.client.chats.create(model=str(self.model))
            except Exception as exc:
                raise LlmError(f"Không mở được chat Gemini: {exc}") from exc
            self.req_num = 0
        text = self.ask(fillPrompt(self.prompt if fresh else self.follow, content))
        self.req_num += 1
        return text


def makeBackend(
    model: str,
    prompt: str,
    follow: str = CONTENT_TAG,
    timeout: int = 1800,
    env: object | None = None,
    max_reqs: int = 5,
    delay: float = 0.0,
) -> Backend:
    """follow: mẫu cho các tin nhắn sau trong cùng hội thoại (có {CONTENT})."""
    if model in {"codex", "non-codex"}:
        return CodexCli(prompt, follow, timeout, stateful=model not in STATELESS)
    if model in {"claude", "non-claude"}:
        return ClaudeCli(prompt, follow, timeout, stateful=model not in STATELESS)
    if model == "gemini":
        if env is None:
            raise SetupError("Gemini cần config/env.py.")
        return GeminiApi(prompt, follow, timeout, env, max_reqs=max_reqs, delay=delay)
    raise SetupError(f"Model không hỗ trợ: {model}")


def openBackend(opt: LlmOpt) -> Backend:
    return makeBackend(opt.model, opt.prompt, follow=opt.follow, timeout=opt.timeout,
                       env=opt.env, max_reqs=opt.max_reqs, delay=opt.delay)


def sessLimit(opt: LlmOpt) -> int:
    """Số ký tự tối đa của một phần gửi đi.

    Model stateless gửi prompt kèm mỗi phần, nên phần phải ngắn lại.
    """
    if opt.model not in STATELESS:
        return opt.limit
    room = opt.limit - len(fillPrompt(opt.prompt, ""))
    if room < 1:
        raise SetupError(f"Prompt dài {len(opt.prompt):,} ký tự, vượt giới hạn {opt.limit:,}.")
    return room


def sendAll(backend: Backend, parts: list[str], verbose: bool = False) -> list[str]:
    """Gửi lần lượt các phần trong một hội thoại mới, trả về các câu trả lời.

    Lỗi giữa chừng được gắn thêm .where = 'phiên i/n'.
    """
    backend.start()
    replies: list[str] = []
    for i, part in enumerate(parts, start=1):
        tick = time.monotonic()
        try:
            reply = backend.send(part)
        except LlmError as exc:
            exc.where = f"phiên {i}/{len(parts)}"
            raise
        replies.append(reply)
        if verbose:
            took = fmtTime(time.monotonic() - tick)
            print(f"      phiên {i}/{len(parts)}  {fmtChars(len(part))} → "
                  f"{fmtChars(len(reply))} ký tự  {took}", flush=True)
    return replies


def askMd(backend: Backend, text: str, opt: LlmOpt) -> list[str]:
    """Gửi một file Markdown trong một hội thoại mới; dài hơn giới hạn thì chia theo đoạn."""
    if not text.strip():
        raise LlmError("file đầu vào rỗng")
    return sendAll(backend, splitMd(text, sessLimit(opt)), opt.verbose)
