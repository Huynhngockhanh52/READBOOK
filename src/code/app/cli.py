"""Command line, run from the READBOOK folder: python -m app <command>.

  serve                  start the app and open it in the browser (default)
  sync                   re-scan BOOKS, covers, table of contents, import data/management/summaries/*.md
  summarize [options]    write summaries with an LLM (see services/summary.py)
  paths [options]        write the learning paths of the branches with an LLM (see services/paths.py)
  ingest [options]       new books in BOOKS/adds: rename, move into BOOKS, summarize, rebuild their paths
  retaxonomy [--apply]   move every book to a new field tree (data/taxonomy.txt + data/taxonomy_map.txt)
  set-admin NAME         create the admin account or reset its password (asks for the password)
  import-meta FILE...    restore a backup made by export-meta
  export-meta FILE       write all metadata (incl. reading status and notes) to one JSON file
"""
from __future__ import annotations

import argparse
import getpass
import socket
import sys
import threading
import webbrowser
from pathlib import Path

from app.config import load_settings
from app.db import connect
from management.repositories import fields as fields_repo
from app.repositories import users as users_repo
from app.errors import InvalidInput
from app.services import auth
from management.services import ingest, metadata, paths, retaxonomy, summary
from management.services.startup import prepare


def portInUse(port: int) -> bool:
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) == 0


def lanAddress() -> str | None:
    """This computer's address in the local network (no packet is sent)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return None


def cmd_serve(args) -> None:
    import uvicorn

    from app.api import create_app

    settings = load_settings()
    if portInUse(settings.port):
        print(f"Thư viện đang chạy sẵn ở {settings.local_url}, mở trình duyệt…")
        webbrowser.open(settings.local_url)
        return
    print("Đang chuẩn bị thư viện…")
    with connect(settings.db_path) as con:
        prepare(con, settings, log=print)
        if users_repo.adminUser(con) is None:
            print("CHÚ Ý: chưa có tài khoản admin. Tạo bằng: .venv\\Scripts\\python -m app set-admin admin")
    print(f"Thư viện: {settings.local_url}  (đóng cửa sổ này để tắt)")
    lan = lanAddress() if settings.host in ("0.0.0.0", "::") else None
    if lan:
        print(f"Máy khác trong mạng LAN: http://{lan}:{settings.port}")
    if not args.no_browser:
        threading.Timer(1.0, webbrowser.open, args=(settings.local_url,)).start()
    uvicorn.run(create_app(settings), host=settings.host, port=settings.port, log_level="warning")


def cmd_sync(_) -> None:
    settings = load_settings()
    with connect(settings.db_path) as con:
        print(prepare(con, settings, log=print))


def cmd_summarize(args) -> None:
    settings = load_settings()
    with connect(settings.db_path) as con:
        prepare(con, settings, log=print)          # files, covers, TOC must be current first
        res = summary.runSummary(con, settings, model=args.model, use_api=args.api, limit=args.limit,
                                 force=args.force, stems=args.book or None, jobs=args.jobs)
    print(f"Xong {res['done']}/{res['books']} cuốn; lỗi {len(res['failed'])}"
          + (f"; dừng vì hết quota: {res['stopped']}" if res["stopped"] else ""))
    if res["stopped"]:
        sys.exit(75)


def cmd_paths(args) -> None:
    settings = load_settings()
    with connect(settings.db_path) as con:
        prepare(con, settings, log=print)
        fids = None
        if args.branch:
            ids = fields_repo.id_by_path(con)
            fids = {ids[b.lower()] for b in args.branch if b.lower() in ids}
            if not fids:
                sys.exit('Không có nhánh nào như vậy. Dùng đường dẫn đầy đủ, vd: "Malware & Reverse Engineering/Malware Analysis"')
        res = paths.runPaths(con, settings, model=args.model, use_api=args.api, fids=fids, force=args.force,
                             notify=print)
    print(f"Xong {res['done']}/{res['branches']} nhánh; lỗi {len(res['failed'])}"
          + (f"; dừng vì hết quota: {res['stopped']}" if res["stopped"] else ""))
    if res["stopped"]:
        sys.exit(75)


def cmd_ingest(args) -> None:
    settings = load_settings()
    with connect(settings.db_path) as con:
        rep = ingest.runIngest(con, settings, model=args.model, use_api=args.api, jobs=args.jobs,
                               use_llm=not args.no_llm, notify=print)
    print(f"Thêm {len(rep['added'])} file, trùng {len(rep['dups'])} file (để ở BOOKS/adds/_trung)")


def cmd_set_admin(args) -> None:
    password = sys.stdin.readline().rstrip("\r\n") if args.password_stdin else getpass.getpass("Mật khẩu admin: ")
    settings = load_settings()
    with connect(settings.db_path) as con:
        auth.setAdmin(con, args.name, password)
    print(f"Đã đặt tài khoản admin '{args.name}'")


def cmd_import(args) -> None:
    settings = load_settings()
    with connect(settings.db_path) as con:
        for file in args.files:
            report = metadata.import_file(con, Path(file), overwrite_edited=args.force)
            print(f"{file}: cập nhật {report.updated} cuốn")
            for label, items in (("Bỏ qua vì bạn đã sửa trong app", report.skipped_edited),
                                 ("Không tìm thấy sách", report.unknown_books),
                                 ("Không có lĩnh vực", report.unknown_fields)):
                if items:
                    print(f"  {label}: " + "; ".join(items))


def cmd_retaxonomy(args) -> None:
    settings = load_settings()
    with connect(settings.db_path) as con:
        try:
            plan = retaxonomy.applyMove(con, settings, log=print) if args.apply else retaxonomy.planMove(con, settings)
        except InvalidInput as err:
            sys.exit(str(err))
    printPlan(plan, applied=args.apply)


def printPlan(plan: dict, applied: bool) -> None:
    from collections import Counter

    print(f"Lĩnh vực: thêm {len(plan['add'])}, xoá {len(plan['drop'])}")
    print(f"\n{len(plan['moved'])} cuốn có tóm tắt hoặc đã sửa tay, chuyển theo taxonomy_map.txt:")
    for book in plan["moved"]:
        mark = " [ban]" if book["by"] == "ban" else ""
        print(f"  {book['stem']}{mark}")
        print("      -> " + " ; ".join(book["after"]))
    tops = Counter(b["guess"][0].split("/")[0] for b in plan["reguess"])
    print(f"\n{len(plan['reguess'])} cuốn có lĩnh vực do máy đoán, đoán lại theo luật mới:")
    for top, count in tops.most_common():
        print(f"  {count:4}  {top}")
    if plan["paths_drop"]:
        print(f"\nBỏ {len(plan['paths_drop'])} lộ trình do LLM viết (nhánh cũ không còn; vẫn có trong bản sao lưu).")
    if plan["paths_keep"]:
        print(f"Giữ {len(plan['paths_keep'])} lộ trình bạn chỉnh tay trong data/paths/{retaxonomy.LEGACY}/: "
              + "; ".join(plan["paths_keep"]))
    if plan["errors"]:
        print("\nLỖI, cần sửa trước khi chạy --apply:")
        for err in plan["errors"]:
            print(f"  - {err}")
    elif applied:
        print(f"\nXONG. Sửa {plan['rewritten']} file tóm tắt, đoán lại {plan['guessed']} cuốn. Sao lưu: {plan['backup']}")
    else:
        print("\nĐây là bản xem trước, chưa sửa gì. Chạy lại với --apply để làm thật (có sao lưu trước).")


def cmd_rename_book(args) -> None:
    from management.repositories import books as books_repo
    from management.services import rename

    settings = load_settings()
    with connect(settings.db_path) as con:
        row = books_repo.find_by_stem(con, args.book) or (books_repo.get(con, int(args.book)) if args.book.isdigit() else None)
        if row is None:
            sys.exit(f"Không có cuốn: {args.book}")
        try:
            rep = rename.renameBook(con, settings, row["id"], args.new)
        except (InvalidInput, OSError) as err:
            sys.exit(f"Chưa đổi được: {err}")
    print(f"Đã đổi “{row['stem']}” → “{args.new}”: {rep['files']} file sách, {rep['texts']} file chữ, {rep['terms']} trang học.")
    for problem in rep["problems"]:
        print(f"  ! {problem}")
    if rep["translate_folder"]:
        print(f"  Thư mục dịch {rep['translate_folder']} giữ tên cũ (bạn tự đổi nếu muốn).")


def cmd_export(args) -> None:
    settings = load_settings()
    with connect(settings.db_path) as con:
        print(f"Đã ghi {metadata.export_all(con, Path(args.file))} cuốn vào {args.file}")


def main(argv: list[str] | None = None) -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="python -m app", description="Thư viện sách cá nhân")
    sub = parser.add_subparsers(dest="command")
    serve = sub.add_parser("serve", help="mở thư viện")
    serve.add_argument("--no-browser", action="store_true")
    sub.add_parser("sync", help="quét lại BOOKS, cover, mục lục, nhập data/management/summaries")
    summ = sub.add_parser("summarize", help="viết tóm tắt bằng LLM (mặc định claude -p)")
    summ.add_argument("--model", choices=sorted(summary.MODEL_NAMES), default="claude",
                      help="CLI dùng ở chế độ non-interactive (mặc định claude)")
    summ.add_argument("--api", action="store_true", help="gọi qua API (Gemini, key trong config/env.py)")
    summ.add_argument("--limit", type=int, default=30, help="số cuốn tối đa (0 = tất cả)")
    summ.add_argument("--book", action="append", help="chỉ tóm tắt cuốn này (tên file bỏ đuôi); lặp lại được")
    summ.add_argument("--force", action="store_true", help="viết lại cả cuốn đã có tóm tắt do LLM viết")
    summ.add_argument("--jobs", type=int, default=1, help="số cuốn gọi song song")
    pth = sub.add_parser("paths", help="tạo lộ trình học cho từng nhánh bằng LLM")
    pth.add_argument("--model", choices=sorted(summary.MODEL_NAMES), default="claude")
    pth.add_argument("--api", action="store_true", help="gọi qua API (Gemini)")
    pth.add_argument("--branch", action="append", help="chỉ nhánh này (đường dẫn lĩnh vực cấp 2); lặp lại được")
    pth.add_argument("--force", action="store_true", help="ghi đè cả nhánh bạn đã chỉnh tay")
    ing = sub.add_parser("ingest", help="xử lý sách mới trong BOOKS/adds")
    ing.add_argument("--model", choices=sorted(summary.MODEL_NAMES), default="claude")
    ing.add_argument("--api", action="store_true", help="gọi qua API (Gemini)")
    ing.add_argument("--jobs", type=int, default=1, help="số cuốn gọi song song")
    ing.add_argument("--no-llm", action="store_true", help="chỉ đổi tên, chuyển và quét; không gọi LLM")
    adm = sub.add_parser("set-admin", help="tạo hoặc đổi mật khẩu tài khoản admin")
    adm.add_argument("name")
    adm.add_argument("--password-stdin", action="store_true", help="đọc mật khẩu từ stdin thay vì hỏi")
    imp = sub.add_parser("import-meta", help="khôi phục từ file JSON export-meta")
    imp.add_argument("files", nargs="+")
    imp.add_argument("--force", action="store_true", help="ghi đè cả những cuốn bạn đã sửa trong app")
    rtx = sub.add_parser("retaxonomy", help="chuyển mọi cuốn sang cây lĩnh vực mới (xem trước nếu thiếu --apply)")
    rtx.add_argument("--apply", action="store_true", help="làm thật: sao lưu rồi chuyển")
    ren = sub.add_parser("rename-book", help="đổi tên một cuốn: file trong BOOKS, database, tóm tắt, mục lục, lộ trình, Terminology")
    ren.add_argument("book", help="tên file bỏ đuôi (stem) hoặc id")
    ren.add_argument("new", help='tên mới, ví dụ "Claude Code for Non-Programmers (2026)"')
    exp = sub.add_parser("export-meta", help="xuất toàn bộ dữ liệu ra JSON")
    exp.add_argument("file")
    args = parser.parse_args(argv)
    if args.command is None:
        args = parser.parse_args(["serve"])
    handlers = {"serve": cmd_serve, "sync": cmd_sync, "summarize": cmd_summarize, "paths": cmd_paths,
                "ingest": cmd_ingest, "set-admin": cmd_set_admin, "retaxonomy": cmd_retaxonomy,
                "import-meta": cmd_import, "export-meta": cmd_export, "rename-book": cmd_rename_book}
    handlers[args.command](args)


if __name__ == "__main__":
    main()
