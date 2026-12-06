# `projects/` 小组作品工作区

全班所有个人及小组项目都放在本目录下，**每组独立一个子目录**，互不干扰。

## 目录命名规范

```text
projects/G01-项目简称/
```

- 组号以 [docs/小组名录与汇报排期.md](../docs/小组名录与汇报排期.md) 登记的两位编号为准（如 `G01`、`G08`、`G12`）。
- 组号与项目简称之间用英文短横线 `-` 连接，不要放空格。

## 单个项目目录推荐结构

```text
projects/G01-项目简称/
├── proposal.md        # 节点 1（W2 周一 08:30 前）：立项方案书（复制 templates/proposal-template.md）
├── README.md          # 节点 2（结课汇报）与节点 3（最终作品）：项目说明、公网/Demo 链接、成员分工与全员个人网站链接、开源声明
├── postmortem.md      # 节点 3（最终作品）：技术经济账与真实失败复盘表（也可并入 README.md 独立一节）
├── DESIGN.md          # 推荐：视觉与交互一致性约定（含护画红线与禁止项）
├── slides/            # 节点 2（结课汇报）与节点 3（最终作品留档）：汇报演示文稿（HTML 或 ≤10 MB 的 PDF）
├── assets/            # 压缩后的展示静帧、界面截图、调研照片（单图请压到 2 MB 以内）
└── src/               # 可选：项目源码或自定义 Skill（若源码在独立公网仓库，在 README.md 贴链接即可）
```

> **提醒**：
> 1. 网页/交互类项目的成品请部署到公网（GitHub Pages / Vercel / Cloudflare Pages），把正式链接写进 `README.md`。
> 2. 高清视频成片、长音频、大模型权重不要直接塞进仓库，请放 B 站/网盘/HuggingFace/GitHub Release 并贴可访问链接。
> 3. 提 PR 前在仓库根目录跑一次 `python3 scripts/pr_check.py`，绿色通过后再推送。
