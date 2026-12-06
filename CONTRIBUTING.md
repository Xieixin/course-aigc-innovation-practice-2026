# 协作与 PR 提交协议

本文档是本仓库 Git 协作与 Pull Request（PR）格式的唯一规则。课程考核与评分细则请看 [docs/课程须知与考核标准.md](docs/课程须知与考核标准.md)。

---

## 一、5 种 PR 标题前缀（统一规范）

提交 PR 时，标题必须以以下 5 个中文标签之一开头：

| 标签 | 何时用 | 改动目录 | 性质 |
|---|---|---|---|
| `[立项]` | 提交第 2 周立项方案书 `proposal.md` | `projects/GXX-项目简称/` | 必交 |
| `[结课汇报]` | 第 3 周提交小组完整方案（+已有 Demo）与全员个人网站链接 | `projects/GXX-项目简称/` | 必交 |
| `[最终作品]` | 教务处最晚截止日前提交 4 样最终作品交付物 | `projects/GXX-项目简称/` | 必交 |
| `[方案变更]` | 与老师沟通敲定后调整选题或技术路线，更新 `proposal.md` | `projects/GXX-项目简称/` | 按需 |
| `[共享]` | 向全班推荐好项目、工具、网站、博主、Skill、Prompt、论文、数据集或避坑笔记 | `shared/` | 自愿 |

**标题示例**：
- `[立项] G03 津门声音地图`
- `[结课汇报] G03 津门声音地图`
- `[最终作品] G03 津门声音地图`
- `[共享] 推荐 Paper Trails 立体书拆解与盲审思路`

---

## 二、标准工作流（4 条命令搞定）

> 切记：永远不要直接在 `main` 分支上写作业，否则下一次同步源仓库时很容易冲突。

```bash
# 1. 把本地 main 安全同步到源仓库最新状态（只快进，绝不覆盖你的改动）
bash scripts/sync-upstream.sh

# 2. 从最新 main 开一条本次任务专属分支
git checkout -b g03-proposal

# 3. 写完文档或代码后，先跑本地红线自检
python3 scripts/pr_check.py

# 4. 提交并推到你自己的 Fork，然后在 GitHub 网页点 "Compare & pull request"
git add projects/G03-项目简称
git commit -m "[立项] G03 项目简称"
git push -u origin g03-proposal
```

详细操作、同步异常或冲突解决请翻 [docs/Git与PR速查卡.md](docs/Git与PR速查卡.md)。

---

## 三、自动化红线检查（7 项硬规则）

每次提 PR 时，GitHub Actions 会自动运行 `python3 scripts/pr_check.py`。本仓库实行**“硬红线自动卡，软建议课堂聊”**——以下 7 条全部通过即可顺利进入审阅与合并，不会因为标点措辞卡死你的 PR：

1. **零密钥泄露**：扫描常见 API Key、Token、私钥头与 `.env` 文件，一旦发现立刻拦截。
2. **零本地垃圾目录**：禁止提交 `.obsidian/`、`.DS_Store`、`node_modules/`、`__pycache__/`、`.venv/`、`dist/`、`build/` 等目录。
3. **文件体积可控**：
   - 常规文件（图片、文档、源码等）单文件 **≤ 5 MB**；
   - 汇报文稿 `slides/*.pdf` 放宽至 **≤ 10 MB**；
   - 图片太大请先用 `python3 scripts/compress_images.py 你的图片目录` 瘦身；
   - 视频成片、大音频包、模型权重一律放外链（B 站、网盘、HuggingFace、GitHub Release 等），在 `README.md` 贴可访问链接。
4. **目录边界锁**：学生 PR 只能新增或修改**本组 `projects/GXX-项目简称/`**（每次 PR 仅限一个小组目录）或 **`shared/`** 下的文件，禁止修改 `docs/`、`templates/`、`scripts/`、`.github/`、根目录文件或其他小组目录。
5. **命名与路径规范**：项目目录须遵循 `projects/G01-项目简称/` 格式（两位数字组号 `G01`–`G99` + 连字符 `-` + 简短名称），不带空格或奇怪符号。
6. **网页项目禁止只填本地地址**：`README.md` 中若填写在线体验/部署链接，严禁只给 `http://localhost` 或 `http://127.0.0.1`。
7. **YAML 头与模板占位检查**：
   - Markdown 文件顶部的 YAML frontmatter 必须语法合法；**凡带 `@` 的 GitHub 用户名必须加双引号**（正确：`"@zhangsan"`，错误：`@zhangsan`，不加引号会弄坏 Obsidian 数据库视图）；
   - 禁止把模板里没改完的 `【请填写...】`、`[待填...]` 原样交上来。

---

## 四、5 条避坑铁律（上学期高频翻车总结）

1. **不要用 Obsidian 一键同步整仓而不看改动列表**：提交前一定跑 `git status`，确认没有顺手把 `.obsidian/` 插件配置或别人的文件加进来。
2. **不要把多次作业堆在同一条分支上**：立项开 `g03-proposal`，第 3 周结课汇报切回 `main` 开 `g03-report`，最终作品交付再切回 `main` 开 `g03-final`。
3. **不要为了省事手改老师文件**：哪怕编辑器自动格式化了 `README.md` 或 `项目总览.base`，提交前请用 `git checkout -- README.md` 还原。
4. **共享区不限形态但写清来源**：往 `shared/` 推荐好项目、工具、博主、Skill、Prompt 或论文时，直接复制 `templates/shared-resource-template.md`，写清链接和“为什么推荐”，单文件或独立子目录都可以。
5. **本地先跑 `pr_check.py`**：本地绿灯再 `push`，省掉来回改 PR 的时间。
