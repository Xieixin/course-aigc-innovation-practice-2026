#!/usr/bin/env bash
# 安全同步课程源仓库（upstream）最新版到本地 main —— 只「快进」，绝不覆盖你的改动。
#
# 用法：在仓库根目录或任意子目录运行
#   bash scripts/sync-upstream.sh
#   （可选：传入自定义源仓库 URL，如 bash scripts/sync-upstream.sh https://github.com/ORG/REPO.git）

set -u

DEFAULT_UPSTREAM_URL="https://github.com/TAFA-SAIA/course-aigc-innovation-practice-2026.git"
UPSTREAM_URL="${1:-$DEFAULT_UPSTREAM_URL}"

ROOT="$(git rev-parse --show-toplevel 2>/dev/null)"
if [ -z "$ROOT" ]; then
  echo "✗ 当前不在 Git 仓库目录内，请先 cd 到课程仓库根目录再运行。"
  exit 1
fi
cd "$ROOT" || exit 1

if ! git remote get-url upstream >/dev/null 2>&1; then
  git remote add upstream "$UPSTREAM_URL"
  echo "已添加 upstream 远程 → $UPSTREAM_URL"
fi

if ! git diff-index --quiet HEAD -- 2>/dev/null; then
  echo "⚠ 检测到未提交的本地修改——脚本不会覆盖你的文件。"
  echo "  请先 git commit 或 git stash，再重新运行本脚本。"
  exit 1
fi

echo "正在拉取源仓库最新更新..."
if ! git fetch upstream; then
  echo "✗ 拉取失败，请检查网络连接以及 GitHub 登录权限（gh auth status）。"
  exit 1
fi

CUR="$(git branch --show-current)"
if ! git checkout main >/dev/null 2>&1; then
  echo "✗ 切换到 main 分支失败，请检查本地是否存在 main 分支。"
  exit 1
fi

if git merge --ff-only upstream/main; then
  echo "✓ 本地 main 已无损快进到源仓库最新状态。"
else
  echo "⚠ 你的本地 main 与源仓库分叉了（可能之前直接在 main 上做过提交）。"
  echo "  脚本不强行重置、不丢弃任何文件。解决办法见 docs/Git与PR速查卡.md 第六节。"
  if [ -n "$CUR" ] && [ "$CUR" != "main" ]; then
    git checkout "$CUR" >/dev/null 2>&1
  fi
  exit 1
fi

if [ -n "$CUR" ] && [ "$CUR" != "main" ]; then
  git checkout "$CUR" >/dev/null 2>&1
  echo "✓ 已切回你原来的工作分支 [$CUR]（分支内容原封不动）。"
fi

echo "完成！接下来建议从 main 开新分支写作业：git checkout -b g01-proposal"
