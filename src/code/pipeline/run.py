#!/usr/bin/env python3
"""Pipeline: chạy trọn một cuốn trong một lượt.

    python src/code/pipeline/run.py -i "data/2026/<sách>" [-m codex] [-p 01,02] [-c 2] [--ocr]
        [--review skip|wait] [--slide-model codex] [-t base_red] [--no-pdf]

1/3 Dịch   translate/pipeline.py, bước 1-4 cho các chương (phần đã có tự bỏ qua; mọi chương đã tách thì bỏ bước 1,
           vốn cần file sách gốc).
2/3 Duyệt  --review wait: còn chương chưa có bản trong trans/done/ thì in [CHỜ DUYỆT] cùng danh sách rồi dừng (mã 0);
           duyệt ở Translate rồi chạy lại đúng lệnh, phần đã xong được bỏ qua.
           --review skip (mặc định): đi tiếp; slide lấy done/ nếu có, không thì docx/ (không chép docx/ sang done/).
3/3 Slide  slide/pipeline.py, bước 1-5 (--no-pdf: 1-4).
Không bao giờ làm lại phần đã có (không có --overwrite).
Mã thoát: 0 xong hoặc đang chờ duyệt, 1 lỗi (dừng, không sang giai đoạn sau), 75 hết quota (chạy lại đúng lệnh).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

CODE_DIR = Path(__file__).resolve().parent.parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from slide import pipeline as slide_pipe  # noqa: E402
from slide.service import listTemplates  # noqa: E402
from translate import pipeline as trans_pipe  # noqa: E402
from utils.bookdir import openBook  # noqa: E402
from utils.config import ConfigError  # noqa: E402
from utils.console import setUtf8  # noqa: E402
from utils.llm import MODELS  # noqa: E402
from utils.steps import EXIT_ERR, EXIT_OK, EXIT_STOP, rerunCmd  # noqa: E402

SCRIPT = "python src/code/pipeline/run.py"
translate_main = trans_pipe.main                  # module-level so tests can stand in for the two stages
slide_main = slide_pipe.main


def parseArgs(argv: Sequence[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(prog="pipeline/run.py", description="Chạy trọn một cuốn: dịch → duyệt → slide.")
    ap.add_argument("-i", "--input", required=True, type=Path, help="thư mục sách data/<năm>/<tên>")
    ap.add_argument("-m", "--model", choices=MODELS, default="codex", help="model dịch (bước 3)")
    ap.add_argument("-p", "--part", default="", help="các chương, ví dụ 01,02 (bỏ trống: cả cuốn)")
    ap.add_argument("-c", "--columns", type=int, help="số cột khi trích text PDF")
    ap.add_argument("--ocr", action="store_true", help="PDF ảnh: nhận dạng chữ")
    ap.add_argument("--review", choices=("skip", "wait"), default="skip",
                    help="skip: làm slide từ DOCX luôn; wait: chờ duyệt xong mới làm slide")
    ap.add_argument("--slide-model", choices=MODELS, default="codex", help="model slide (bước 2, 3)")
    ap.add_argument("-t", "--template", help="template slide")
    ap.add_argument("--no-pdf", action="store_true", help="không xuất PDF (bước 5)")
    return ap.parse_args(argv)


def say(text: str) -> None:
    print(text, flush=True)


def main(argv: Sequence[str] | None = None) -> int:
    setUtf8()
    argv = list(sys.argv[1:] if argv is None else argv)
    args = parseArgs(argv)
    rerun = rerunCmd(SCRIPT, argv)
    try:
        if args.template and args.template not in listTemplates():      # before hours of translation, not after
            raise ConfigError(f"Không có template {args.template!r} (có: {', '.join(listTemplates())})")
        book = openBook(args.input)
        picked = [k.strip() for k in args.part.split(",") if k.strip()]
        keys = picked or list(book.keys)
        say(f"Sách : {book.name} ({book.kind}) · {len(keys)}/{len(book.keys)} chương")
        part = ["-p", ",".join(picked)] if picked else []

        cut = all(book.partPath(k).is_file() for k in keys)              # step 1 needs the book file: skip it if done
        tsteps = "234" if cut else "1234"
        say(f"\n== 1/3 Dịch (bước {tsteps[0]}-4) ==")
        targ = ["-i", str(args.input), "-s", tsteps, "-m", args.model, *part]
        if args.columns:
            targ += ["-c", str(args.columns)]
        if args.ocr:
            targ.append("--ocr")
        code = translate_main(targ, rerun=rerun)
        if code != EXIT_OK:
            say("[DỪNG] Phần dịch chưa xong; slide chưa làm.")
            return code

        say("\n== 2/3 Duyệt ==")
        if args.review == "wait":
            missing = [k for k in keys if not book.donePath(k).is_file()]
            if missing:
                say(f"[CHỜ DUYỆT] {len(missing)} chương chưa duyệt: {', '.join(missing)}. Duyệt ở Translate rồi chạy "
                    "lại Pipeline: phần đã xong được bỏ qua.")
                return EXIT_OK
            say("Đã duyệt đủ các chương.")
        else:
            say("Không chờ duyệt: slide lấy bản đã duyệt (done/) nếu có, không thì bản DOCX (docx/).")

        steps = "1234" if args.no_pdf else "12345"
        say(f"\n== 3/3 Slide (bước {steps[0]}-{steps[-1]}) ==")
        sarg = ["-i", str(args.input), "-s", steps, "-m", args.slide_model, *part]
        if args.template:
            sarg += ["-t", args.template]
        code = slide_main(sarg, rerun=rerun)
        if code == EXIT_OK:
            say("\n[XONG] Pipeline đã chạy hết cuốn.")
        return code
    except (ConfigError, OSError) as exc:
        print(f"[LỖI] {exc}", file=sys.stderr)
        return EXIT_ERR
    except KeyboardInterrupt:
        print("\n[DỪNG] Đã dừng theo yêu cầu.", file=sys.stderr)
        return EXIT_STOP


if __name__ == "__main__":
    raise SystemExit(main())
