# seagaruda Blog-Index 基础架构笔记

## 仓库与分支

| 仓库 | 用途 |
|------|------|
| `seagaruda/TechBlogs` | 技术文章源（.md 文件） |
| `seagaruda/blog-index` | 博客主页前端（Vue + Vercel） |

**关键**：`blog-index` 的 **default branch 是 `herbert`**，不是 `main`。
Vercel 自动绑定 default branch → 所有 push 必须推到 `herbert`，推 `main` 对线上无影响。

## 自动同步链路

```
TechBlogs main push .md
  → GitHub Actions sync-posts.yml
  → 生成 posts.json（解析 YAML frontmatter）
  → push 到 blog-index/herbert/public/posts.json
  → Vercel 触发构建
  → www.seagaruda.com 更新（1~3 分钟）
```

## 前端语言路由（FeaturedPosts.vue）

- 语言按钮显示 **"中"**（当前是英文）→ `isZh=false` → 走 `/posts.json`（TechBlogs GitHub 文章）
- 语言按钮显示 **"EN"**（当前是中文）→ `isZh=true` → 走 `/api/wechat-rss`（微信公众号文章）

语言状态存在 `localStorage["blog-language"]`，切换时 `window.location.reload()`。

**绝对不要把两条路由合并成"统一走 /posts.json"** — 这会破坏中文模式的微信文章展示。

## Serverless Function: /api/wechat-rss

- 文件：`blog-index/api/wechat-rss.js`（Vercel serverless）
- 上游：`https://rss.seagaruda.com/feeds/all.atom`（wewe-rss 实例，已运行）
- 返回格式与 `/posts.json` 一致（`{generated_at, posts: [...]}`）
- 缓存：`s-maxage=600, stale-while-revalidate=1200`

测试命令：
```bash
curl -s https://www.seagaruda.com/api/wechat-rss | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['generated_at']); [print(p['title']) for p in d['posts'][:3]]"
```

## 排障 SOP：Latest Posts 区块消失

1. **检查 posts.json 数据**
   ```bash
   curl -s https://www.seagaruda.com/posts.json | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['generated_at'], len(d['posts']))"
   ```
   - 数据正确但区块消失 → 问题在前端渲染

2. **确认 Vercel 部署的是哪个分支**
   ```bash
   GH_CONFIG_DIR=$HOME/.config/gh gh api repos/seagaruda/blog-index/deployments --jq '[.[:3] | .[] | {env:.environment, ref:.ref[0:8]}]'
   ```
   - Production 必须指向 `herbert` 分支的 commit

3. **检查 herbert 分支上的 posts.json**
   ```bash
   GH_CONFIG_DIR=$HOME/.config/gh gh api 'repos/seagaruda/blog-index/contents/public/posts.json?ref=herbert' --jq '{sha:.sha, size:.size}'
   ```

4. **检查 /api/wechat-rss 是否可用**（中文模式下区块消失的主因）
   ```bash
   curl -s -o /dev/null -w '%{http_code}' https://www.seagaruda.com/api/wechat-rss
   ```
   - 非 200 → wechat-rss 函数有问题，查 Vercel function logs

5. **检查 FeaturedPosts.vue 源码**
   - 确认 `onMounted` 里 `isZh ? fetchWechatPosts() : fetchGithubPosts()` 两条路由都完整

## 常见坑

| 坑 | 现象 | 修复 |
|----|------|------|
| workflow 推了 `main` 而不是 `herbert` | posts.json 更新但线上不变 | 改 workflow `ref: herbert` + `git push origin herbert` |
| `[skip ci]` 在 commit message 里 | workflow 成功但 Vercel 跳过构建 | 去掉 commit message 里的 `[skip ci]` |
| `vercel.json` 含非法字段（如 `nodeVersion`） | Vercel schema 校验失败，构建报错 | 删除非法字段；Node 版本用 `.nvmrc` 或 Vercel 控制台设置 |
| 中文模式 /api/wechat-rss 报错 | 整个 Latest Posts 区块消失（无 error UI） | 检查 wechat-rss 函数和上游 RSS |
| 把中文路由"修复"成统一走 /posts.json | 中文用户看不到微信文章 | 还原 `isZh ? fetchWechatPosts() : fetchGithubPosts()` |

## 文章 YAML frontmatter 格式

posts.json 生成脚本会解析 .md 文件头部的 YAML frontmatter：

```yaml
---
title: "文章标题"
date: "2026-06-10"
summary: "文章摘要"
slug: "url-friendly-slug"
tags: ["Tag1", "Tag2"]
lang: "zh"
---
```

缺少 frontmatter 的文件会 fallback 到从正文提取 H1 和第一段。
