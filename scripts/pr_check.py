#!/usr/bin/env python3
"""《AIGC创新应用实践》课程仓库 PR 硬红线检查脚本。

同时支持：
1. 学生本地提 PR 前自检：python3 scripts/pr_check.py
2. GitHub Actions CI 自动检查：python3 scripts/pr_check.py --base <sha> --head <sha> --pr-title "..."

只卡 7 条客观机器红线，内容与创意深浅留给课堂点评。
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Set, Tuple

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None

REPO_ROOT = Path(__file__).resolve().parent.parent

ALLOWED_STUDENT_PREFIXES = (
    "[立项]",
    "[结课汇报]",
    "[最终作品]",
    "[方案变更]",
    "[共享]",
)
MAINTAINER_PREFIX = "[维护]"
DEFAULT_MAINTAINERS = {"RexGrey"}

MAX_FILE_BYTES = 5 * 1024 * 1024          # 常规文件 5 MB
MAX_SLIDES_PDF_BYTES = 10 * 1024 * 1024   # slides/*.pdf 10 MB

BANNED_PATH_SEGMENTS = {
    ".obsidian",
    ".trash",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    ".pytest_cache",
    ".vscode",
    ".idea",
    "dist",
    "build",
    ".next",
    ".nuxt",
}
BANNED_FILENAMES = {
    ".DS_Store",
    "Thumbs.db",
    "Desktop.ini",
}
BANNED_EXTENSIONS = {
    ".pyc",
    ".mp4",
    ".mov",
    ".avi",
    ".mkv",
    ".rar",
    ".7z",
    ".safetensors",
    ".ckpt",
    ".pt",
    ".pth",
    ".onnx",
    ".gguf",
}
BANNED_SECRET_EXTENSIONS = {".pem", ".key", ".p12"}

PROTECTED_EXACT = {
    "README.md",
    "CONTRIBUTING.md",
    "项目总览.base",
    ".gitignore",
    "projects/README.md",
    "shared/README.md",
}
PROTECTED_PREFIXES = (
    ".github/",
    "docs/",
    "templates/",
    "scripts/",
)

PROJECT_DIR_RE = re.compile(r"^G\d{2}-[^\s/\\:*?\"<>|]+$")

SECRET_PATTERNS: Sequence[Tuple[str, re.Pattern[str]]] = (
    ("Anthropic API Key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    ("OpenRouter API Key", re.compile(r"\bsk-or-v1-[A-Za-z0-9]{20,}\b")),
    ("OpenAI / 通用 sk- 密钥", re.compile(r"\bsk-[A-Za-z0-9_-]{24,}\b")),
    ("GitHub Token", re.compile(r"\b(?:ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|gho_[A-Za-z0-9]{30,})\b")),
    ("Google API Key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("私钥块", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
)
DUMMY_SECRET_MARKERS = (
    "your_key",
    "your-api-key",
    "example",
    "placeholder",
    "sk-xxxx",
    "sk-test",
    "replace_me",
)

TEXT_EXTENSIONS = {
    ".md", ".txt", ".py", ".js", ".ts", ".jsx", ".tsx", ".json", ".yaml", ".yml",
    ".toml", ".ini", ".cfg", ".html", ".css", ".scss", ".svg", ".sh", ".env",
    ".csv", ".base", ".xml", ".sql", ".vue", ".svelte",
}

PLACEHOLDER_PATTERNS = (
    re.compile(r"【请填写"),
    re.compile(r"【请二选一"),
    re.compile(r"【请选一项"),
    re.compile(r"\[待填"),
)

UNQUOTED_AT_RE = re.compile(r"^(\s*(?:-\s*|[A-Za-z0-9_-]+\s*:\s*))(@[^\s'\"#,\]]+)")


def run_git(args: Sequence[str]) -> Tuple[int, str]:
    proc = subprocess.run(
        ["git", "-c", "core.quotepath=false", *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, proc.stdout.strip()


def detect_changed_files(base: Optional[str], head: Optional[str]) -> List[str]:
    files: Set[str] = set()

    if base and head:
        rc, out = run_git(["diff", "--name-only", "--diff-filter=ACMR", f"{base}...{head}"])
        if rc != 0:
            rc, out = run_git(["diff", "--name-only", "--diff-filter=ACMR", base, head])
        if rc == 0 and out:
            files.update(line.strip() for line in out.splitlines() if line.strip())
        return sorted(files)

    # 本地模式：优先对比 upstream/main 或 main，再加上工作区未提交/未追踪改动
    base_ref = None
    for candidate in ("upstream/main", "origin/main", "main"):
        rc, _ = run_git(["rev-parse", "--verify", candidate])
        if rc == 0:
            base_ref = candidate
            break

    if base_ref:
        rc, out = run_git(["diff", "--name-only", "--diff-filter=ACMR", f"{base_ref}...HEAD"])
        if rc == 0 and out:
            files.update(line.strip() for line in out.splitlines() if line.strip())

    for cmd in (
        ["diff", "--name-only", "--diff-filter=ACMR"],
        ["diff", "--cached", "--name-only", "--diff-filter=ACMR"],
        ["ls-files", "--others", "--exclude-standard"],
    ):
        rc, out = run_git(cmd)
        if rc == 0 and out:
            files.update(line.strip() for line in out.splitlines() if line.strip())

    # 也把未忽略的 .obsidian / .env 等未追踪文件抓出来（即便 .gitignore 忽略也检查已追踪的）
    return sorted(files)


def is_secret_filename(rel: str) -> bool:
    name = Path(rel).name
    lower = name.lower()
    if lower == ".env" or (lower.startswith(".env.") and lower != ".env.example"):
        return True
    if lower.startswith("secrets.") or ("credentials" in lower and lower.endswith(".json")):
        return True
    if Path(rel).suffix.lower() in BANNED_SECRET_EXTENSIONS:
        return True
    return False


def is_probably_text(path: Path) -> bool:
    if path.suffix.lower() in TEXT_EXTENSIONS or path.name.startswith(".env"):
        return True
    try:
        chunk = path.read_bytes()[:4096]
    except OSError:
        return False
    return b"\x00" not in chunk


def extract_frontmatter(text: str) -> Optional[Tuple[str, int]]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            return "\n".join(lines[1:idx]), idx + 1
    return None


def strip_fenced_code(text: str) -> str:
    out_lines: List[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            out_lines.append(line)
    return "\n".join(out_lines)


def check_files(
    changed_files: Sequence[str],
    pr_title: Optional[str] = None,
    pr_author: Optional[str] = None,
    bypass_boundary: bool = False,
) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []

    maintainers = set(DEFAULT_MAINTAINERS)
    env_maintainers = os.environ.get("COURSE_MAINTAINERS", "")
    for item in env_maintainers.split(","):
        if item.strip():
            maintainers.add(item.strip())

    is_maintainer = bypass_boundary or (bool(pr_author) and pr_author in maintainers)

    # 0. PR 标题检查（仅传入 --pr-title 时）
    if pr_title is not None:
        title = pr_title.strip()
        valid_prefixes = ALLOWED_STUDENT_PREFIXES + ((MAINTAINER_PREFIX,) if is_maintainer else ())
        if not title.startswith(valid_prefixes):
            errors.append(
                f"[标题规范] PR 标题必须以 {' / '.join(ALLOWED_STUDENT_PREFIXES)} 之一开头，当前为：{title!r}"
            )

    if not changed_files:
        warnings.append("未检测到待检查的新增或修改文件（如果你刚改完还没保存或已在干净 main 分支，属正常情况）。")
        return errors, warnings

    touched_groups: Set[str] = set()
    touched_shared = False

    for rel in changed_files:
        norm = rel.replace("\\", "/")
        while norm.startswith("./"):
            norm = norm[2:]
        norm = norm.lstrip("/")
        abs_path = REPO_ROOT / norm
        parts = Path(norm).parts
        filename = Path(norm).name
        suffix = Path(norm).suffix.lower()

        # 1. 垃圾目录与禁止文件
        hit_banned_seg = [seg for seg in parts[:-1] if seg in BANNED_PATH_SEGMENTS]
        if hit_banned_seg or filename in BANNED_FILENAMES or suffix in BANNED_EXTENSIONS:
            reason = (
                f"禁止目录 {hit_banned_seg[0]}/"
                if hit_banned_seg
                else f"禁止文件或媒体后缀 {filename}"
            )
            errors.append(
                f"[垃圾/大媒体拦截] {norm}（{reason}）。本地配置/依赖不要提交；视频成片与大模型权重请改放外链。"
            )
            continue

        # 2. 敏感凭证文件名
        if is_secret_filename(norm):
            errors.append(
                f"[密钥安全] 禁止提交敏感凭证文件：{norm}。请改为本地 .env（已被 .gitignore 忽略），仓库只保留 .env.example。"
            )
            continue

        # 3. 边界锁与路径命名（教师维护豁免）
        if not is_maintainer:
            if norm in PROTECTED_EXACT or norm.startswith(PROTECTED_PREFIXES):
                errors.append(
                    f"[越界修改] 学生 PR 不允许修改受保护文件：{norm}。请用 `git checkout upstream/main -- {norm}` 还原。"
                )
            elif norm.startswith("projects/"):
                if len(parts) < 3:
                    errors.append(
                        f"[路径规范] {norm} 不能直接放在 projects/ 根目录，请放入本组目录 projects/GXX-项目简称/。"
                    )
                else:
                    group_dir = parts[1]
                    if not PROJECT_DIR_RE.match(group_dir):
                        errors.append(
                            f"[命名规范] 小组目录名 `{group_dir}` 不合规，须为 `G01-项目简称` 格式（两位组号 + 短横线 + 无空格简称）。"
                        )
                    else:
                        touched_groups.add(group_dir)
            elif norm.startswith("shared/"):
                touched_shared = True
            else:
                errors.append(
                    f"[越界修改] 未知路径：{norm}。学生 PR 只能修改 `projects/GXX-项目简称/` 或 `shared/` 下的文件。"
                )

        if not abs_path.exists() or abs_path.is_dir():
            continue

        # 4. 文件体积检查
        size = abs_path.stat().st_size
        is_slides_pdf = (
            norm.startswith("projects/")
            and len(parts) >= 4
            and parts[2] == "slides"
            and suffix == ".pdf"
        )
        limit = MAX_SLIDES_PDF_BYTES if is_slides_pdf else MAX_FILE_BYTES
        if size > limit:
            mb = size / (1024 * 1024)
            limit_mb = limit // (1024 * 1024)
            hint = "图片请先跑 `python3 scripts/compress_images.py`；大文件请放外链。"
            errors.append(
                f"[体积超限] {norm} 大小 {mb:.2f} MB，超过上限 {limit_mb} MB。{hint}"
            )

        # 5. 文本内容检查（密钥 + YAML + 占位符 + localhost）
        if not is_probably_text(abs_path):
            continue

        try:
            content = abs_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            warnings.append(f"[编码提醒] {norm} 不是标准 UTF-8 文本，跳过正文扫描。")
            continue

        # 5a. 扫描硬编码密钥
        for line_no, line in enumerate(content.splitlines(), 1):
            lower_line = line.lower()
            if any(m in lower_line for m in DUMMY_SECRET_MARKERS):
                continue
            for label, pattern in SECRET_PATTERNS:
                if pattern.search(line):
                    errors.append(
                        f"[密钥泄露] {norm}:{line_no} 疑似包含真实 {label}！请立刻删除并去对应平台吊销重签。"
                    )

        # 仅对学生区 Markdown 做 YAML / 占位符 / localhost 检查
        in_student_zone = norm.startswith("projects/") or norm.startswith("shared/")
        if not (in_student_zone and suffix == ".md"):
            continue

        # 5b. YAML frontmatter 合法性与 @username 引号检查
        fm = extract_frontmatter(content)
        parsed_fm = None
        if fm is not None:
            fm_text, _ = fm
            for fm_line_no, fm_line in enumerate(fm_text.splitlines(), 2):
                if UNQUOTED_AT_RE.match(fm_line):
                    errors.append(
                        f"[YAML 语法] {norm}:{fm_line_no} 中的 @用户名 未加双引号（会弄坏 Obsidian 数据库视图），请改为 `\"@用户名\"`。"
                    )
            if yaml is not None:
                try:
                    parsed_fm = yaml.safe_load(fm_text)
                    if parsed_fm is not None and not isinstance(parsed_fm, dict):
                        errors.append(f"[YAML 语法] {norm} 顶部 frontmatter 必须是键值对结构。")
                except Exception as exc:
                    errors.append(f"[YAML 语法] {norm} 顶部 frontmatter 解析失败：{exc}")
        else:
            if filename in ("proposal.md", "README.md") and norm.startswith("projects/"):
                warnings.append(
                    f"[视图提醒] {norm} 缺少顶部 YAML frontmatter，将不会自动出现在 `项目总览.base` 表格里（可参考 templates/ 补齐）。"
                )
            elif norm.startswith("shared/") and norm != "shared/README.md":
                warnings.append(
                    f"[视图提醒] {norm} 缺少顶部 YAML frontmatter，建议复制 templates/shared-resource-template.md 的头部属性以便自动入库。"
                )

        # 5c. 模板未替换占位符检查（忽略代码块内示例）
        prose = strip_fenced_code(content)
        for pat in PLACEHOLDER_PATTERNS:
            m = pat.search(prose)
            if m:
                errors.append(
                    f"[未填模板] {norm} 仍残留模板占位符 `{m.group(0)}...`，请替换成你的真实内容后再提交。"
                )
                break

        # 5d. 结课 README 禁止 demo_url 只填 localhost
        if norm.startswith("projects/") and filename == "README.md":
            demo_url = ""
            if isinstance(parsed_fm, dict) and parsed_fm.get("demo_url"):
                demo_url = str(parsed_fm["demo_url"]).strip()
            else:
                m_demo = re.search(r"^\s*demo_url\s*:\s*(.+)$", fm[0] if fm else "", re.M)
                if m_demo:
                    demo_url = m_demo.group(1).strip().strip("\"'")

            if re.search(r"(?:localhost|127\.0\.0\.1)", demo_url, re.I):
                errors.append(
                    f"[部署红线] {norm} 的 demo_url 填了本地地址（{demo_url}）。网页/交互类成品必须部署到公网（如 GitHub Pages / Vercel / Cloudflare Pages）。"
                )
            elif re.search(r"公网体验地址[^\n]*(?:localhost|127\.0\.0\.1)", prose, re.I):
                errors.append(
                    f"[部署红线] {norm} 的「公网体验地址」不能填写 localhost / 127.0.0.1，请填写正式公网链接。"
                )

    # 6. 单次 PR 只能动一个小组目录
    if not is_maintainer and len(touched_groups) > 1:
        errors.append(
            f"[越界修改] 单次 PR 同时修改了多个小组目录：{', '.join(sorted(touched_groups))}。每次 PR 只能改本组目录。"
        )

    # 7. PR 标题与改动目录语义联动检查
    if pr_title is not None and not is_maintainer:
        title = pr_title.strip()
        if title.startswith("[共享]") and touched_groups:
            errors.append("[类型不匹配] `[共享]` PR 请只改动 `shared/` 目录，不要混入 `projects/` 改动。")
        if title.startswith(("[立项]", "[方案变更]", "[结课汇报]", "[最终作品]")):
            if not touched_groups:
                errors.append(f"[类型不匹配] `{title[:6]}` PR 未改动任何 `projects/GXX-项目简称/` 文件。")
            elif touched_shared:
                warnings.append("提示：你把 `projects/` 作业和 `shared/` 共享资源合在了同一个 PR，建议下次分开提更清晰。")
            if title.startswith("[立项]") and len(touched_groups) == 1:
                gdir = next(iter(touched_groups))
                if not (REPO_ROOT / "projects" / gdir / "proposal.md").exists():
                    errors.append(f"[缺少文件] `[立项]` PR 须包含 `projects/{gdir}/proposal.md`。")
            if title.startswith(("[结课汇报]", "[最终作品]")) and len(touched_groups) == 1:
                gdir = next(iter(touched_groups))
                if not (REPO_ROOT / "projects" / gdir / "README.md").exists():
                    errors.append(f"[缺少文件] `{title[:6]}` PR 须包含 `projects/{gdir}/README.md`（并写明全员个人网站链接）。")
                if title.startswith("[最终作品]") and not (REPO_ROOT / "projects" / gdir / "postmortem.md").exists():
                    warnings.append(
                        f"提示：`projects/{gdir}/` 下未见独立 `postmortem.md`（若已把失败复盘表写进 `README.md` 独立一节则符合要求）。"
                    )

    return errors, warnings


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="《AIGC创新应用实践》PR 硬红线检查")
    parser.add_argument("--base", help="Git 对比基准 SHA/分支（CI 模式传入）")
    parser.add_argument("--head", help="Git 目标 SHA/分支（CI 模式传入）")
    parser.add_argument("--pr-title", help="Pull Request 标题")
    parser.add_argument("--pr-author", help="Pull Request 提交者 GitHub 用户名")
    parser.add_argument("--files", nargs="*", help="显式指定待检查的相对路径列表（测试/定向自检用）")
    parser.add_argument("--bypass-boundary", action="store_true", help="教师维护模式：跳过目录边界锁")
    args = parser.parse_args(argv)

    changed = args.files if args.files is not None else detect_changed_files(args.base, args.head)
    errors, warnings = check_files(
        changed_files=changed,
        pr_title=args.pr_title,
        pr_author=args.pr_author,
        bypass_boundary=args.bypass_boundary,
    )

    print(f"已扫描 {len(changed)} 个变动文件。")
    if warnings:
        print("\n⚠️ 温馨提示（不拦截合并）：")
        for w in warnings:
            print(f"  - {w}")

    if errors:
        print(f"\n❌ 发现 {len(errors)} 项硬红线问题，请修复后重新提交：")
        for idx, err in enumerate(errors, 1):
            print(f"  {idx}. {err}")
        return 1

    print("\n✅ 全部 7 项硬红线检查通过，可以放心提交 PR！")
    return 0


if __name__ == "__main__":
    sys.exit(main())
