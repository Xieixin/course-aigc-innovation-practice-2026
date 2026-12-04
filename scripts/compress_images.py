#!/usr/bin/env python3
"""跨平台图片瘦身脚本（长边 <= 2000px，JPEG 质量 82，去除冗余元数据）。

自动按以下优先级选用压缩后端，免去强制装 ImageMagick 的烦恼：
1. Python Pillow (PIL)
2. macOS 系统自带 sips（零依赖）
3. ImageMagick (magick / convert)

用法：
  python3 scripts/compress_images.py projects/G01-项目/assets/cover.png
  python3 scripts/compress_images.py projects/G01-项目/assets/
  python3 scripts/compress_images.py projects/G01-项目/assets/ --inplace
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List

MAX_DIM = 2000
JPEG_QUALITY = 82
WARN_MB = 2.0
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def detect_backend() -> str:
    try:
        import PIL.Image  # noqa: F401
        return "pillow"
    except ImportError:
        pass
    if shutil.which("sips"):
        return "sips"
    if shutil.which("magick"):
        return "magick"
    if shutil.which("convert"):
        return "convert"
    return "none"


def compress_pillow(src: Path, dst: Path) -> None:
    from PIL import Image, ImageOps

    with Image.open(src) as img:
        img = ImageOps.exif_transpose(img)
        if max(img.size) > MAX_DIM:
            img.thumbnail((MAX_DIM, MAX_DIM), Image.Resampling.LANCZOS)

        ext = dst.suffix.lower()
        if ext in (".jpg", ".jpeg"):
            if img.mode in ("RGBA", "P", "LA"):
                img = img.convert("RGB")
            img.save(dst, format="JPEG", quality=JPEG_QUALITY, optimize=True)
        elif ext == ".webp":
            img.save(dst, format="WEBP", quality=JPEG_QUALITY, method=4)
        else:
            img.save(dst, format="PNG", optimize=True)


def compress_sips(src: Path, dst: Path) -> None:
    if src != dst:
        shutil.copy2(src, dst)
    cmd = ["sips", "-Z", str(MAX_DIM)]
    if dst.suffix.lower() in (".jpg", ".jpeg"):
        cmd += ["-s", "formatOptions", str(JPEG_QUALITY)]
    cmd += [str(dst)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def compress_im(backend: str, src: Path, dst: Path) -> None:
    cmd = [
        backend,
        str(src),
        "-resize",
        f"{MAX_DIM}x{MAX_DIM}>",
        "-quality",
        str(JPEG_QUALITY),
        "-strip",
        str(dst),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def collect_targets(target: Path) -> List[Path]:
    if target.is_file():
        return [target]
    if target.is_dir():
        files = [
            p
            for p in sorted(target.rglob("*"))
            if p.is_file()
            and p.suffix.lower() in IMAGE_EXTS
            and "-compressed" not in p.stem
        ]
        return files
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description="课程仓库跨平台图片瘦身脚本")
    parser.add_argument("target", help="单个图片文件或包含图片的目录")
    parser.add_argument("--inplace", action="store_true", help="直接覆盖原文件（默认生成 -compressed 副本）")
    args = parser.parse_args()

    backend = detect_backend()
    if backend == "none":
        print("❌ 未找到可用图片压缩后端。请安装 Pillow：`python3 -m pip install pillow`")
        return 1

    target = Path(args.target)
    files = collect_targets(target)
    if not files:
        print(f"❌ 未在 `{target}` 找到可处理的图片（支持 jpg/jpeg/png/webp）。")
        return 1

    print(f"使用后端：{backend}（共 {len(files)} 张图片，长边上限 {MAX_DIM}px）\n")
    for src in files:
        before_kb = src.stat().st_size / 1024
        dst = src if args.inplace else src.with_name(f"{src.stem}-compressed{src.suffix}")
        try:
            if backend == "pillow":
                compress_pillow(src, dst)
            elif backend == "sips":
                compress_sips(src, dst)
            else:
                compress_im(backend, src, dst)
        except Exception as exc:
            print(f"❌ 压缩失败 {src}: {exc}")
            continue

        after_kb = dst.stat().st_size / 1024
        after_mb = after_kb / 1024
        mark = "⚠️ 仍大于 2 MB，建议转为 JPG 或降尺寸" if after_mb > WARN_MB else "✅"
        print(f"{mark} {src.name} ({before_kb:.0f} KB) → {dst.name} ({after_kb:.0f} KB)")

    print("\n完成！请检查压缩后画质，确认无误再 git add。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
