# Git 与 PR 一页速查卡

各位上学期已经跑通过 Fork → Branch → PR 流程，这里不再从零讲装机，只浓缩最常用的 5 组命令、Obsidian 视图注意事项、密钥安全底线和 6 个高频报错急救法。

---

## 一、首次拿到本仓库（只需做一次）

1. 在 GitHub 网页点右上角 **Fork**，复制到自己账号下。
2. 克隆你自己的 Fork 到本地，并加上上游源仓 `upstream`（以下地址待老师建好远端仓后替换为正式 URL）：

```bash
git clone https://github.com/你的用户名/course-aigc-innovation-practice-2026.git
cd course-aigc-innovation-practice-2026
git remote add upstream https://github.com/TAFA-SAIA/course-aigc-innovation-practice-2026.git
```

---

## 二、每次交作业标准 5 步

```bash
# 1. 先安全同步老师源仓库最新版（只快进，绝不覆盖你的工作分支）
bash scripts/sync-upstream.sh

# 2. 基于最新 main 开一条本次作业分支（不要直接在 main 上改！）
git checkout main
git checkout -b g03-proposal

# 3. 写完内容后，先看改了哪些文件（防止夹带 .obsidian/ 或误改老师文件）
git status

# 4. 跑本地红线检查，全绿后再提交
python3 scripts/pr_check.py

# 5. 提交并推送，再去 GitHub 网页点 Compare & pull request
git add projects/G03-项目简称
git commit -m "[立项] G03 项目简称"
git push -u origin g03-proposal
```

> **提示**：如果需要把图片瘦身到 2 MB 以内，提交前先跑：
> `python3 scripts/compress_images.py projects/G03-项目简称/assets`

---

## 三、多人同组协作怎么不打架

同一个小组目录（如 `projects/G03-项目简称/`）建议采用最省心的两种方式之一：
- **方式 A（推荐）**：由组长 Fork 一次并把队员加为自己 Fork 仓库的 Collaborator，队员把各自负责的文件写好后推到组长 Fork 的同一分支，由组长统一跑 `pr_check.py` 后向课程主仓发 PR。
- **方式 B**：每人负责不同文件（例如 A 写 `proposal.md`、B 写 `src/`、C 放 `slides/`），互不改同一行文本，合并前先 `git pull --rebase`。

---

## 四、Obsidian 打开 `项目总览.base` 看不到我的项目？

先查这 3 件事：
1. **文件最顶部**是否有成对的 `---` frontmatter，且 `type` 字段没拼错（`project-proposal` / `project-readme` / `shared-resource` / `skill`）。
2. **`@用户名` 必须加双引号**：YAML 规范里 `@` 是保留符号，写 `members: [@zhangsan]` 会直接把整段 frontmatter 判坏；必须写成 `members: ["@zhangsan"]` 或 `contributor: "@zhangsan"`。
3. **不要把 `.obsidian/` 提进 PR**：你可以用 Obsidian 打开本仓库浏览，但 `.gitignore` 已屏蔽 `.obsidian/`，切勿强行 `git add -f .obsidian`。

---

## 五、API 密钥与隐私安全底线

- 所有 API Key 放本地 `.env` 文件中（`.gitignore` 已自动忽略 `.env`），仓库里只提交不含真实密钥的 `.env.example`（如 `OPENAI_API_KEY=your_key_here`）。
- 如果**不小心把真实密钥提交到了 Git 历史里**：只删掉文件再新 commit 是不够的（Git 历史里依然看得见）。请立刻去对应 API 平台**吊销并重新生成该 Key**，再联系老师处理提交记录。

---

## 六、6 个高频报错急救包

| 现象 / 报错 | 原因 | 最快解法 |
|---|---|---|
| `sync-upstream.sh` 提示“你的 main 和源头分叉了” | 之前不小心直接在 `main` 分支提交了东西 | 把 `main` 上的改动先切去新分支：`git branch backup-my-work`，再把 `main` 对齐上游：`git checkout main && git reset --hard upstream/main`（`backup-my-work` 完好保留） |
| `pr_check.py` 报“越界修改了受保护目录” | 编辑器顺手改了 `README.md` / `docs/` 或其他组文件 | 只还原误改文件：`git checkout upstream/main -- README.md`（若还没加 `upstream`，用 `git checkout main -- 文件路径`），再重新 commit |
| `pr_check.py` 报“禁止提交垃圾目录 `.obsidian/` 或 `node_modules/`” | 之前被追踪过或强行加进了暂存区 | 从 Git 索引移出但保留本地文件：`git rm -r --cached .obsidian node_modules`，再提交 |
| `git push` 提示 `rejected (fetch first)` 或密码认证失败 | GitHub 网页已禁用密码推送，须用 SSH 或 PAT；或远端比本地新 | 配好 `gh auth login` 或 SSH Key；若远端有新提交先 `git pull --rebase` 再 push |
| GitHub Pages 部署后网页里的图片全部裂开 | 图片写了绝对路径 `/assets/a.png`（丢了仓库子路径）或文件名大小写不一致 | 全部改用**相对路径** `./assets/a.png`，并确认大小写与实际文件名完全一致（Linux 服务器区分 `.PNG` 和 `.png`） |
| `git diff` 显示整份文件每一行都变红 | Windows（CRLF）与 macOS/Linux（LF）换行符混用 | 跑一次 `git config core.autocrlf input`，只改你真正要改的段落，不要全仓格式化别人的文件 |
