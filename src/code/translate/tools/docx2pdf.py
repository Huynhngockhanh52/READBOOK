#!/usr/bin/env python3
"""Chuyển mọi DOCX trong một thư mục sang PDF (mặc định vào pdf_vi/ bên cạnh).

    python src/code/translate/tools/docx2pdf.py <thư mục done> [--backend word]
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

CODE_DIR = Path(__file__).resolve().parents[2]
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from translate.tools.chapter import ChapterError, listChapters  # noqa: E402
from utils.console import setUtf8  # noqa: E402


class ConvertError(RuntimeError):
    """Không chuyển được DOCX sang PDF."""


@dataclass(frozen=True)
class ConvertJob:
    source: Path
    output: Path


def parseArgs(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Chuyển toàn bộ DOCX trong một thư mục sang PDF.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("input_dir", nargs="?", type=Path,
                        help="Thư mục chứa các file <tên>_<chương>.docx (thay cho -i).")
    parser.add_argument("-i", "--input", dest="input_path", type=Path,
                        help="Thư mục DOCX đầu vào; bỏ trống thì dùng ./done.")
    parser.add_argument("-o", "--output", dest="output_dir", type=Path,
                        help="Thư mục PDF; mặc định là pdf_vi nằm cạnh thư mục input.")
    parser.add_argument("--backend", choices=("auto", "word", "libreoffice"), default="auto",
                        help="Công cụ dùng để chuyển đổi.")
    parser.add_argument("--front-matter", action="store_true",
                        help="Cho phép hậu tố cover, foreword, preface, intro trước chương số.")
    parser.add_argument("--overwrite", action="store_true",
                        help="Ghi đè các file PDF đã tồn tại.")
    return parser.parse_args(argv)


def collectJobs(
    input_arg: Path, output_arg: Path | None, overwrite: bool, front_ok: bool = False
) -> tuple[Path, list[ConvertJob]]:
    input_dir = input_arg.expanduser().resolve()
    if not input_dir.is_dir():
        raise ConvertError(f"Không tìm thấy thư mục DOCX: {input_dir}")
    files = listChapters(input_dir, ".docx", front_ok)
    if not files:
        raise ConvertError(f"Không có file .docx trong: {input_dir}")
    if output_arg is not None:
        output_dir = output_arg.expanduser().resolve()
    else:
        output_dir = input_dir.parent / "pdf_vi"
    if output_dir.exists() and not output_dir.is_dir():
        raise ConvertError(f"Output phải là một thư mục: {output_dir}")
    jobs = [ConvertJob(path, output_dir / f"{path.stem}.pdf") for path in files]
    existing = [job.output.name for job in jobs if job.output.exists()]
    if existing and not overwrite:
        raise ConvertError(
            f"Output đã tồn tại: {', '.join(existing)}. Dùng --overwrite để ghi đè."
        )
    return output_dir, jobs


def findPwsh() -> str:
    command = shutil.which("powershell.exe") or shutil.which("powershell")
    if command is None:
        raise ConvertError("Không tìm thấy PowerShell để điều khiển Microsoft Word.")
    return command


def checkPdf(path: Path) -> None:
    if not path.is_file() or path.stat().st_size < 5:
        raise ConvertError(f"Không tạo được PDF hợp lệ: {path}")
    with path.open("rb") as pdf_file:
        if pdf_file.read(5) != b"%PDF-":
            raise ConvertError(f"File kết quả không phải PDF: {path}")


def viaWord(jobs: list[ConvertJob], output_dir: Path) -> None:
    """Mở một Word ẩn qua PowerShell (COM) và xuất lần lượt từng file."""
    powershell = findPwsh()
    temp_paths = [
        output_dir / f".{job.output.stem}.{os.getpid()}.{index}.tmp.pdf"
        for index, job in enumerate(jobs)
    ]
    manifest = [
        {"source": str(job.source), "output": str(tmp)}
        for job, tmp in zip(jobs, temp_paths)
    ]
    manifest_path: Path | None = None
    script = r"""
$ErrorActionPreference = 'Stop'
$items = Get-Content -LiteralPath $env:DOCX2PDF_MANIFEST_PATH -Raw -Encoding UTF8 | ConvertFrom-Json
$word = $null
try {
    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0
    foreach ($item in @($items)) {
        $doc = $null
        try {
            $doc = $word.Documents.Open([string]$item.source, $false, $true)
            $doc.ExportAsFixedFormat([string]$item.output, 17)
        }
        finally {
            if ($null -ne $doc) { $doc.Close($false) }
        }
    }
}
finally {
    if ($null -ne $word) { $word.Quit() }
}
"""
    try:
        file_id, manifest_raw = tempfile.mkstemp(
            prefix=".docx2pdf_", suffix=".json", dir=str(output_dir)
        )
        manifest_path = Path(manifest_raw)
        with os.fdopen(file_id, "w", encoding="utf-8-sig") as manifest_file:
            json.dump(manifest, manifest_file, ensure_ascii=False)

        process_env = os.environ.copy()
        process_env["DOCX2PDF_MANIFEST_PATH"] = str(manifest_path)
        result = subprocess.run(
            [
                powershell,
                "-NoLogo",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                script,
            ],
            env=process_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            raise ConvertError(
                "Microsoft Word không thể chuyển DOCX sang PDF"
                + (f": {detail}" if detail else ".")
            )

        for tmp in temp_paths:
            checkPdf(tmp)
        for job, tmp in zip(jobs, temp_paths):
            tmp.replace(job.output)
    finally:
        if manifest_path is not None:
            manifest_path.unlink(missing_ok=True)
        for tmp in temp_paths:
            tmp.unlink(missing_ok=True)


def findOffice() -> str:
    candidates = (
        shutil.which("soffice"),
        shutil.which("libreoffice"),
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
    )
    for c in candidates:
        if c and Path(c).is_file():
            return str(c)
    raise ConvertError(
        "Không tìm thấy LibreOffice. Hãy cài LibreOffice hoặc dùng --backend word."
    )


def viaOffice(jobs: list[ConvertJob], output_dir: Path) -> None:
    soffice = findOffice()
    for job in jobs:
        with tempfile.TemporaryDirectory(prefix=".docx2pdf_", dir=output_dir) as tmp:
            result = subprocess.run(
                [
                    soffice,
                    "--headless",
                    "--convert-to",
                    "pdf",
                    "--outdir",
                    tmp,
                    str(job.source),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            temp_path = Path(tmp) / f"{job.source.stem}.pdf"
            if result.returncode != 0 or not temp_path.exists():
                detail = (result.stderr or result.stdout).strip()
                raise ConvertError(
                    f"LibreOffice không thể chuyển {job.source.name}"
                    + (f": {detail}" if detail else ".")
                )
            checkPdf(temp_path)
            temp_path.replace(job.output)


def run(args: argparse.Namespace) -> list[Path]:
    if args.input_dir is not None and args.input_path is not None:
        raise ConvertError("Chỉ truyền input một lần: dùng -i hoặc positional.")
    input_dir = args.input_path or args.input_dir or Path("done")
    output_dir, jobs = collectJobs(
        input_dir,
        args.output_dir,
        args.overwrite,
        args.front_matter,
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    backend = args.backend
    if backend == "auto":
        backend = "word" if os.name == "nt" else "libreoffice"

    print(f"Input:   {jobs[0].source.parent}")
    print(f"Output:  {output_dir}")
    print(f"Backend: {backend} | files: {len(jobs)}")
    for i, job in enumerate(jobs, start=1):
        print(f"[{i}/{len(jobs)}] {job.source.name} -> {job.output.name}")

    if backend == "word":
        viaWord(jobs, output_dir)
    else:
        viaOffice(jobs, output_dir)
    return [job.output for job in jobs]


def main(argv: Sequence[str] | None = None) -> int:
    setUtf8()
    try:
        outputs = run(parseArgs(argv))
    except (ConvertError, ChapterError) as exc:
        print(f"[LỖI] {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Đã hủy.", file=sys.stderr)
        return 130
    print(f"Hoàn tất: {len(outputs)} file PDF")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
