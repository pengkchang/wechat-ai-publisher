---
name: wechat-ai-publisher
description: 自动采集 AI 热门内容，撰写公众号文章，生成配图并发布到微信公众号草稿箱。当用户说"发布AI热点"、"写公众号文章"、"采集AI内容"、"publish AI news"时触发。
homepage: https://github.com/bbwdadfg/wechat-ai-publisher
metadata: {"openclaw":{"emoji":"📰","requires":{"bins":["bash","curl","jq","uv"],"env":["GEMINI_API_KEY"]}}}
---

# 微信公众号 AI 热点自动发布工具

## 支持的文章类型

| 类型 | 触发信号 | 步骤差异 |
|------|----------|----------|
| AI 热点资讯 | "发布AI热点"、"采集AI内容" | 需要 Step 2 搜索采集 |
| 行业思考/技术分析 | "写一篇思考文章"、"发表到公众号" | 跳过 Step 2，直接由 AI 撰写 |
| 指定素材写作 | 用户提供原始资料或背景 | 跳过 Step 2，基于用户提供内容写作 |

行业思考文章（技术分析型）写作要点：
- 结构：问题引入 → 现状分析 → 解决框架 → 落地挑战 → 合规/标准 → 结语
- 风格：准确克制，有具体案例、标准名称、技术细节，避免泛泛而谈
- 表格：复杂对比用 HTML table 呈现，比列表更清晰
- 引用块：用于强调核心原则或金句

## 完整链路

```
1. 询问用户配置（主题、风格、配图数量）
       ↓
2. [可选] Exa/Tavily 搜索采集素材（热点资讯类需要，思考文章类可跳过）
       ↓
3. 撰写文章（Markdown 格式，标注配图位置）
       ↓
4. 调用 nanobanana API 生成配图
       ↓
5. 上传图片到微信服务器（获取 mmbiz URL）
       ↓
6. 转换为 HTML 并发布到公众号草稿箱
       ↓
7. 提示用户去微信公众号后台检查文章
```

---

## 本机安装（Hermes 环境）

> 详细安装记录见 `references/install-notes.md`。nano-banana-pro shim 脚本见 `scripts/nano-banana-pro-shim.py`（无 OpenClaw 时部署到对应路径即可）。

### 已安装路径
- **Skill 目录**：`$HOME/.hermes/profiles/lingwen/skills/wechat-ai-publisher/`
- **nano-banana-pro 脚本**：`$HOME/.npm-global/lib/node_modules/openclaw/skills/nano-banana-pro/scripts/generate_image.py`
- **uv**：`$HOME/.local/bin/uv`（scripts.sh 已自动加入 PATH）
- **配置文件**：`$HOME/.hermes/profiles/lingwen/skills/wechat-ai-publisher/.env`

### 首次使用前必须填写 .env
```bash
# 编辑配置文件
nano $HOME/.hermes/profiles/lingwen/skills/wechat-ai-publisher/.env
```
填入：`WECHAT_APPID`、`WECHAT_SECRET`、`GEMINI_API_KEY`、`WECHAT_AUTHOR`（可选）

### 脚本执行模式选择（重要）

**正确模式：写独立 `.py` 文件 + `terminal()` 调用，而非 execute_code 或 heredoc。**

原因：
- `.env` 变量需要 `set -a; source .env; set +a` 在 shell 层注入，`execute_code` 是纯 Python 沙箱，无法 source bash 文件
- 长文章 HTML 生成脚本里常有中文弯引号，写进 heredoc 或 `execute_code` 的字符串字面量里极易触发 SyntaxError
- 独立文件可以用 lint 工具提前检查，heredoc 不能

**正确调用模式**：
```python
# 1. 用 write_file 把脚本写到 /tmp/
# 2. 用 terminal() 调用，先 source .env
terminal("""
export HOME="$HOME"
cd $HOME/.hermes/profiles/lingwen/skills/wechat-ai-publisher
set -a; source .env; set +a
python3 /tmp/my_script.py
""")
```

**禁止模式**：
```python
# ❌ execute_code 里调用微信 API（拿不到 .env 变量）
# ❌ 在 heredoc 里写含中文弯引号的长 HTML 生成脚本
# ❌ 脚本内 from dotenv import load_dotenv（系统 Python 没有此包）
```

### Python f-string 中文引号陷阱（高频）

文章正文里经常出现中文弯引号（`"…"` 或 `'…'`），如果这些文字被直接写进 Python f-string 里的 `p()`、`h2()`、`quote()` 函数调用中，Python 解析器会把弯引号当作字符串定界符，触发 `SyntaxError: f-string: invalid syntax`。

**触发场景不限于正文弯引号**，以下任何一种情况都会炸：
- 弯引号嵌套：`h3("从\"管理OS\"转变为\"管理服务\"")`
- 反斜线转义：`code("mysql -h ...\ntelnet ...")` ——f-string 内不能有 `\n` 字面量
- 节标题带引号：`h2("⚠️ 从"管理OS"到"管理服务"")`

**根本解法：HTML 构建不用 f-string，用字符串拼接**

这是经过实战验证的稳健模式。把所有 HTML 片段用 `parts.append()` 拼进列表，最后 `"\n".join(parts)`，彻底消除 f-string 风险：

```python
# ✅ 推荐：字符串拼接模式
parts = []
parts.append('<section style="...">')
parts.append(p("内容段落，可含任意引号和转义字符"))
parts.append(h2("⚠️ 从\"管理OS\"转变为\"管理服务\""))  # ✓ 普通字符串，\转义有效
cmd = "mysql -h <RDS地址> -u <user> -P 3306 -p\ntelnet <RDS地址> 3306"
parts.append(code(cmd))  # ✓ 变量先赋值，再传入
parts.append('</section>')
html = "\n".join(parts)
```

```python
# ❌ 禁止：f-string 包裹所有 HTML
html = f"""
<section>
{h3("从\"管理OS\"转变为\"管理服务\"")}   # ❌ 会报 SyntaxError
{code("mysql ...\ntelnet ...")}            # ❌ \n 在 f-string 里非法
</section>
"""
```

**如果必须用 f-string 的旧代码**，仍可用三选一方案：
1. **删掉引号**：`h2("一、三个世界的冲突")` ← 去掉正文里的弯引号
2. **用书名号/角括号替代**：`"边界"` → `边界`
3. **提前赋变量**：`text = '…含"引号"…'; f"{p(text)}"` ← 变量赋值在 f-string 之外

### 关键安装陷阱
- **Hermes 环境的 `$HOME` ≠ 系统 `$HOME`**：在 Hermes terminal 里 `$HOME` 是 `$HOME/.hermes/profiles/lingwen/home`，而非 `$HOME`。git clone、mkdir 等命令若用 `~` 路径会落到错误位置。始终用绝对路径 `$HOME/...` 操作系统级文件。
- **uv 不在系统 PATH**：uv 安装到 `~/.local/bin`，系统 PATH 里没有。scripts.sh 已在开头加了 `export PATH="$HOME/.local/bin:$PATH"` 解决此问题。
- **Imagen 4 模型名**：正确模型名为 `imagen-4.0-generate-001`（旧版 `imagen-3.0-generate-002` 已下线，会返回 404）。
- **safety_filter_level**：Imagen 4 只支持 `BLOCK_LOW_AND_ABOVE`，其他值返回 400 INVALID_ARGUMENT。
- **图片文字只用英文/数字**：Imagen 4 无法可靠渲染 CJK 字符，生成结果为乱码或日文假名，无论 prompt 怎么写都无法修复。图片中若需标注，一律只用英文和数字。纯视觉图（无文字）是最安全的选择。
- **generate_image.py 参数**（2026-06 验证）：脚本只接受 `--prompt`、`--filename`、`--resolution {1K,2K}`、`--aspect-ratio`，不支持 `--output`、`--model`、`--safety-filter-level`。用 `--filename` 指定输出路径，用 `--help` 确认最新参数列表。
- **Imagen logo/图标生成陷阱**：Imagen 生成 logo 时，prompt 过长或元素叠加太多（鸟+电路+海浪+文字+背景+风格）容易生成偏差极大的图片（纯文字、人像照、风景照等），与预期完全无关。正确策略：**精简 prompt、每个视觉层单独用简短词描述**，例如 `glowing neon blue eagle with spread wings flying over digital ocean, dark navy background, circuit board pattern on wings, holographic grid waves below, SeaGaruda text at bottom`。生成后必须用 vision_analyze 验证效果，效果偏差时换更短更聚焦的 prompt 重试，不要在原 prompt 上叠加修正词。
- **Imagen 生成图里的文字无法精确控制位置和颜色**：当需要在图片上叠加指定颜色/字体的文字（如纯白 brand name）时，**不要依赖 Imagen prompt 来控制文字**——生成结果中文字颜色、位置、重复性都不可控。正确做法：用 PIL 后期叠字：(1) 用 numpy 扫描原图找到文字亮度区域，(2) 用与周围背景相同的颜色 `draw.rectangle()` 精准覆盖，(3) 再用 `draw.text()` 写指定颜色的文字。关键：取背景色时用 `arr[y, x].tolist()` 采样周围像素，不要硬编码颜色值。
- **GitHub 大文件上传用 Python urllib，不用 gh CLI**：`gh api --field content=...` 对大文件（>几十KB）会报"参数列表过长"。正确做法：用 Python `urllib.request` + `subprocess` 调 `gh auth token` 获取 token，直接 PUT 到 GitHub REST API。见本 session upload_logo.py 脚本模式。
- **GitHub Social Preview 无法通过 API 设置**：GitHub 没有开放 social preview 图片的 REST API，只能在 `github.com/<owner>/<repo>/settings` 网页手动上传。生成好图片后发给用户，告知路径即可。
- **微信 IP 白名单**：微信公众平台支持多个 IP，每行一个。本机出口 IP 可通过 API 调用失败的 errcode 40164 报错信息中读取。
- **Imagen 模型名**：可用模型为 `imagen-4.0-generate-001`（非 `imagen-3.0-generate-002`）。通过 `client.models.list()` 查询最新可用列表。
- **safety_filter_level**：Imagen4 只支持 `BLOCK_LOW_AND_ABOVE`，不支持 `BLOCK_ONLY_HIGH`，否则报 400 INVALID_ARGUMENT。
- **图片文字只用英文/数字**：Imagen 4 无法可靠渲染 CJK 字符（中文/日文/韩文），结果为乱码或假名，与 prompt 写法无关。图片标注一律用英文和数字，或完全不要文字。
- **nano-banana-pro 脚本参数**：该脚本只接受 `--prompt`、`--filename`、`--resolution`、`--aspect-ratio` 四个参数。**不支持** `--output`、`--model`、`--safety-filter-level`。传入不支持的参数会报 `unrecognized arguments` 错误导致图片全部生成失败。正确调用：
  ```bash
  uv run generate_image.py --prompt "..." --aspect-ratio 16:9 --filename /tmp/out.png
  ```
- **微信 API IP 白名单**：本机出口 IP 为 `187.92.78.179`，需在公众平台「基本配置 → IP白名单」添加后才能调用 token 接口。
- **调用 scripts.sh 时必须显式设置 `export HOME="$HOME"`**：scripts.sh 里的 `$HOME` 用于定位 nano-banana-pro 脚本路径，若 HOME 是 Hermes 虚拟路径则找不到脚本。在 terminal() 调用里始终先 `export HOME="$HOME"`。
- **generate_image.py 不支持并行 `&` 调用**：Hermes terminal() 不允许 `&` backgrounding，多张配图必须顺序调用，每次单独 uv run，等上一张完成再生成下一张。
- **`from dotenv import load_dotenv` 在系统 Python 里不可用**：系统 Python 没有安装 `python-dotenv` 包。正确做法是在 shell 层 `set -a; source .env; set +a`，再调用 `python3 script.py`，让环境变量通过进程继承传入脚本。脚本内直接 `os.environ["WECHAT_APPID"]` 读取即可，无需任何 load_dotenv 调用。
- **f-string 内禁止 `\n` 字面量**：`code("line1\nline2")` 在 f-string 外调用没问题，但 `f"{code('line1\nline2')}"` 会报 `SyntaxError: f-string expression part cannot include a backslash`。解决：提前赋变量 `cmd = "line1\nline2"` 再传入，或直接用字符串拼接模式替代 f-string（推荐）。
- **微信 API 脚本应写为独立 `.py` 文件**：见上方"脚本执行模式选择"章节。核心原因：避免中文弯引号 SyntaxError + 支持 shell 层 .env 注入。
- **绝对不要把 FeaturedPosts.vue 的语言路由合并成统一走 /posts.json**：中文模式（`isZh=true`）必须走 `/api/wechat-rss`，英文模式走 `/posts.json`。这是设计意图，不是 bug。如果中文模式区块消失，应排查 `/api/wechat-rss` 接口本身，而不是把路由合并。
- **blog-index 的生产分支是 `herbert`，不是 `main`**：`herbert` 是 default branch，Vercel 自动绑定它。sync-posts workflow 必须 `ref: herbert` + `git push origin herbert`。推到 `main` 对线上完全无效。
- **draft/add 字段实测上限（实测值，比文档更严）**：`title` ≤ 63字节（21汉字）；`author` ≤ 6字节（2汉字），中文超3字就报 45110，推荐用 ASCII（如 `Herbert`）；`digest` ≤ 约48字节（16汉字），超过报 45003。错误码 45003 的 hint 里"title size"是误导性文字，实际可能是 digest 超限。调试时用二分法逐字段排查，不要相信 hint 字段名。详见 `references/wechat-draft-api-limits.md`。
- **多次快速测试会触发 API 频率限制，返回伪错误码**：同一分钟内多次拿 token + 多次发草稿测试，后续请求会返回与实际原因不符的错误。解决：复用 token（有效期2小时），测试间隔 ≥ 5秒。
- **thumb_media_id 为空时不要传空字符串**：草稿 API 收到空 `thumb_media_id` 会返回 errcode 40007。封面图上传失败时，用 `**({"thumb_media_id": tid} if tid else {})` 条件展开，跳过该字段而不是传空字符串。

### 微信 API 前置条件：IP 白名单
**必须在首次使用前完成**：微信公众号 API 调用会校验来源 IP。
- 本机出口 IP：`187.92.78.179`（可能变化，每次部署前确认）
- 操作路径：[mp.weixin.qq.com](https://mp.weixin.qq.com) → 设置与开发 → 基本配置 → IP白名单 → 添加
- 错误码 `40164` = IP 不在白名单，需要添加后重试

---

## 配置信息

### 微信公众号 API

- **AppID**: `WECHAT_APPID`（通过环境变量配置）
- **AppSecret**: `WECHAT_SECRET`（通过环境变量配置）

### 图片生成 API

- **模型**: Gemini 3 Pro Image (Nano Banana Pro)
- **API Key**: `GEMINI_API_KEY`（通过环境变量配置）
- **脚本**: OpenClaw 内置的 nano-banana-pro skill

> 配置方法见 `README.md`（本仓库已移除所有硬编码密钥/Token/本地路径）。

---

## 图片配字语言规则

**重要**：图片中的文字一律只用英文和数字，无论文章是什么语言。

Imagen 4 无法可靠渲染 CJK 字符（中文/日文/韩文），生成结果为乱码或日文假名，无法修复，与 prompt 写法无关。

**Prompt 编写规则**：
- 任何语言的文章：图片 prompt 中若需要文字标注，只用英文和数字
- 示例：`"Flowchart: OT → DMZ → AMI → IT, English labels only"`
- 禁止在 prompt 中出现"中文标注"、"简体中文"、"Chinese text"等要求

---

## 执行流程详解

### Step 1: 询问用户配置

**设计思路**：不同主题、风格、配图数量会影响后续所有步骤，所以先收集用户偏好。

如果是交互式运行，可以询问用户；如果是定时任务/自动运行（比如 OpenClaw Cron），则**不要提问**，直接从触发消息里解析参数或使用默认值。

#### 默认配置（建议固定一套）

- 主题：AI工具
- 风格：github
- 配图：封面 + 3 张
- 作者：田威 AI（环境变量 `WECHAT_AUTHOR` 默认值）

支持的参数（建议写在触发语句中）：
- `主题`：例如 `AI工具` / `大模型` / `AI Agent`
- `风格`：例如 `purple` / `orangeheart` / `github`
- `配图`：例如 `仅封面` / `封面+2张` / `封面+3张`
- `作者`：例如 `田威 AI`（会映射到环境变量 `WECHAT_AUTHOR`）

#### 覆盖规则（让用户“诉说”即可）

1. 如果用户/定时任务消息里出现 `主题=...` / `风格=...` / `配图=...` / `作者=...`，则覆盖默认值。
2. 其余自然语言描述（例如“写得更科普一些”“多强调边界和风险”“更偏护理视角”）视为写作约束，AI 可以自由调整结构与措辞以提升可读性。
3. 冲突时以用户指令为准；不确定就保守处理（不编造数据、不夸大结论）。

交互式询问（可选）：

**问题 1 - 文章主题**：
- AI Agent
- 大模型
- AI 工具
- 行业动态
- 自定义

**问题 2 - CSS 风格**：
- 紫色经典 purple（推荐）
- 橙心暖色 orangeheart
- GitHub风格 github
- 其他...

**问题 3 - 配图数量**：
- 仅封面图
- 封面 + 2张配图
- 封面 + 3张配图（推荐）

---

### Step 2: 搜索采集 AI 热点（两阶段深度采集）

**问题**：简单搜索只返回标题和 200 字摘要，内容太浅，写不出有深度的文章。

**解决方案**：两阶段采集

```
阶段 1：广度搜索（发现）
  ↓ 筛选 3-5 篇高质量文章
阶段 2：深度抓取（提取）
  ↓ 获取完整原文内容
```

---

#### 阶段 1：广度搜索（发现相关文章）

**设计思路**：
- **为什么用 Tavily/Exa？** 专为 AI 优化，返回结构化数据
- **为什么搜 3 天？** 太短没素材，太长不新鲜
- **为什么要 10 条？** 足够筛选，但不会太多

**Tavily vs Exa 选择**：
| 场景 | 推荐 | 原因 |
|------|------|------|
| 新闻热点 | Tavily | `topic="news"` 专门优化新闻搜索 |
| 技术文档 | Exa | 对技术内容索引更全面 |
| 综合搜索 | 两者并用 | 互补，覆盖更广 |

```python
# Tavily 搜索（适合新闻热点）
mcp__tavily__tavily-search(
    query="AI artificial intelligence news {主题}",
    topic="news",
    days=3,
    max_results=10,
    search_depth="advanced"  # 使用高级搜索
)

# Exa 搜索（适合技术内容）
mcp__exa__web_search_exa(
    query="AI {主题} latest news tutorial",
    numResults=10
)
```

**筛选标准**（从 10 条中选 3-5 条）：
1. **相关性**：与主题直接相关，不是泛泛而谈
2. **深度**：有具体案例、数据、代码，不是纯新闻稿
3. **新鲜度**：优先最近 3 天的内容
4. **来源质量**：优先技术博客、官方文档、知名媒体

---

#### 阶段 2：深度抓取（获取完整原文）

**关键**：使用 `tavily-extract` 抓取完整文章内容！

```python
# 深度抓取选中的文章（返回完整原文，可达 2 万字）
mcp__tavily__tavily-extract(
    urls=[
        "https://example.com/article1",
        "https://example.com/article2",
        "https://example.com/article3"
    ],
    extract_depth="advanced"  # 高级提取，获取更多内容
)
```

**对比效果**：
| 方法 | 返回内容 | 适用场景 |
|------|----------|----------|
| `tavily-search` | 标题 + 200字摘要 | 发现文章 |
| `tavily-extract` | 完整原文（可达2万字） | 深度阅读 |
| `exa web_search` | 标题 + 摘要 + 部分正文 | 快速了解 |

**为什么要深度抓取？**
- 摘要只有观点，没有论据
- 完整原文有案例、数据、代码
- 深度内容才能写出有价值的文章

---

#### 素材整理模板

抓取完成后，整理成以下格式：

```markdown
## 素材 1：[文章标题]
- **来源**：[URL]
- **核心观点**：[1-2 句话总结]
- **关键数据/案例**：
  - [具体数据点 1]
  - [具体案例 1]
  - [代码片段（如有）]
- **可引用的金句**：[原文中的精彩表述]

## 素材 2：[文章标题]
...

## 素材 3：[文章标题]
...
```

**整理要点**：
1. 提取具体数据（数字、百分比、对比）
2. 提取真实案例（谁用了、怎么用、效果如何）
3. 提取代码片段（如果是技术文章）
4. 记录可引用的原文表述（增加可信度）

---

#### 完整采集流程示例

```python
# 1. 广度搜索
search_results = mcp__tavily__tavily-search(
    query="Claude Code Skills tutorial 2025",
    topic="general",
    max_results=10,
    search_depth="advanced"
)

# 2. 筛选高质量文章（人工或自动）
selected_urls = [
    "https://huggingface.co/blog/...",
    "https://www.siddharthbharath.com/claude-skills/",
    "https://www.youngleaders.tech/p/..."
]

# 3. 深度抓取
full_content = mcp__tavily__tavily-extract(
    urls=selected_urls,
    extract_depth="advanced"
)

# 4. 整理素材（见上方模板）
```

---

### Step 3: 撰写文章

**设计思路**：
- **为什么用 Markdown？** 结构清晰，易于转换为 HTML，支持代码块
- **为什么标记配图位置？** 让后续步骤知道在哪里插入图片，以及图片应该表达什么
- **为什么用科普/护理/科技风格？** 准确克制、步骤清晰、强调边界与可落地性

参考示例文章：[examples/nursing-tech-article.md](./examples/nursing-tech-article.md)

**文章结构设计**：
```
引子（钩子开头，抛出问题或观点）
  ↓
核心内容（3-5 个分点，每点配一张图）
  ↓
价值总结（明确结论）
  ↓
行动号召（引导读者下一步）
```

**输出格式**：Markdown，用注释标记配图位置和描述

```markdown
# 文章标题

开头段落（钩子，吸引读者继续阅读）...

## 第一部分

内容...

<!-- IMAGE_1: 图片描述（根据文章语言决定中英文） -->
<!-- 图片应该可视化这部分的核心概念 -->

## 第二部分

内容...

<!-- IMAGE_2: 图片描述 -->

## 第三部分

内容...

<!-- IMAGE_3: 图片描述 -->

## 总结

结尾（明确结论 + 行动号召）...
```

**配图位置选择原则**：
- **前 1/3**：可视化核心概念或问题
- **中间 1/3**：展示流程、对比或数据
- **后 1/3**：总结图或行动引导

---

### Step 3.5（必须）: vision_analyze 验证封面图质量

**封面图生成后，发布前必须用 `vision_analyze` 检查效果。** 不要盲目上传。

检查要点（让 vision_analyze 回答）：
- 图片主题是否与文章议题匹配？（视觉锚点）
- 是否有足够的视觉冲击力，在手机小屏幕上 3 秒抓眼？
- 深色背景 + 高对比主体 > 浅色平铺风格（公众号封面竞争激烈）
- 有无 CJK 乱码或明显的 Imagen 渲染失败迹象

**如果 vision_analyze 判断「不太适合」，立即重新生成，换更聚焦的 prompt，不要上传劣质封面。**

本session经验：第一版封面（公司组织图 vs 金字塔对比图）被 vision_analyze 判定为「PPT 培训素材风格，缺乏视觉冲击力，主题映射需要读者自行脑补」。重新生成「数字大脑 + 工程师连接」风格后通过，效果显著更好。

### Step 4（可选）: 使用用户提供的真实照片替代 AI 生成配图

如果用户提供了真实照片（截图、手机拍摄等），优先使用真实照片。处理流程：

1. **裁剪比例**：封面图裁成 16:9，正文配图裁成 4:3，使用 PIL 的中心裁剪：
   ```python
   from PIL import Image
   def crop_center(img_path, out_path, ratio_w, ratio_h):
       img = Image.open(img_path)
       w, h = img.size
       target_h = int(w * ratio_h / ratio_w)
       if target_h > h:
           target_h = h; target_w = int(h * ratio_w / ratio_h)
       else:
           target_w = w
       left = (w - target_w) // 2; top = (h - target_h) // 2
       img.crop((left, top, left+target_w, top+target_h)).save(out_path)
   ```
2. **社交媒体截图去UI**：微博/微信截图需先裁掉 UI 边框（顶部约13%、底部约20%、右侧约16%），再做比例裁剪。
3. 裁剪后按正常流程上传微信素材接口。

### Step 4（备用）: 调用 nanobanana 生成配图

**设计思路**：
- **为什么用 nanobanana？** Google 的 Imagen 3 模型，生成质量高，支持中文
- **为什么封面用 16:9？** 公众号封面最佳比例，在列表中显示效果好
- **为什么配图用 4:3？** 文章内图片的标准比例，阅读体验好
- **为什么要中文配字？** 中文文章配中文图，视觉一致性更好

**使用 scripts.sh 里的 generate_image 函数**（通过 nano-banana-pro 脚本调用 Gemini Imagen3）：

```bash
# 加载脚本（会自动设置 PATH 和读取 .env）
cd ~/.hermes/profiles/lingwen/skills/wechat-ai-publisher
set -a; source .env; set +a
source ./scripts.sh

# 生成封面图（16:9，横版，适合列表展示）
cover_file=$(generate_image "封面图描述，中文标注，简体中文文字" "16:9")

# 生成配图（4:3，适合文章内嵌）
img1_file=$(generate_image "配图描述，中文标注，简体中文文字" "4:3")
```

> **本机路径**：nano-banana-pro 脚本位于 `$HOME/.npm-global/lib/node_modules/openclaw/skills/nano-banana-pro/scripts/generate_image.py`，uv 位于 `$HOME/.local/bin/uv`。scripts.sh 已自动将 `$HOME/.local/bin` 加入 PATH。

**Prompt 编写技巧**：
```
[主题] + [具体内容] + [视觉风格] + [颜色调性] + [语言标注]
```

**Prompt 示例**（中文文章）：
- 封面："AI 自动化工作流程图，展示从命令到发布的完整链路，科技感蓝色调，简洁扁平设计，中文标注"
- 配图1："开发者配置 API 的界面示意图，显示 AppID 输入框，深色主题 UI，中文标注"
- 配图2："Python 代码编辑器截图风格，显示图片生成函数，VS Code 深色主题"
- 配图3："微信公众号后台草稿箱界面，显示文章列表，绿色微信品牌色，中文标注"

**Imagen API 已知陷阱**（2026-06 验证）：
- **模型名**：使用 `imagen-4.0-generate-001`（`imagen-3.0-generate-002` 已下线，返回 404）
- **safety_filter_level**：只接受 `"BLOCK_LOW_AND_ABOVE"`，其他值（如 `"BLOCK_ONLY_HIGH"`）返回 400
- **503 UNAVAILABLE**：服务端偶发，等 5 秒重试即可，不是代码问题
- **可用模型列表**（截至 2026-06）：`imagen-4.0-generate-001`、`imagen-4.0-ultra-generate-001`、`imagen-4.0-fast-generate-001`、`gemini-3-pro-image`、`gemini-3.1-flash-image`

**常见问题**：
- 图片没有中文？→ 确保 prompt 末尾加"，中文标注，简体中文文字"
- 图片风格不一致？→ 所有图片使用相同的风格描述词

---

### Step 5: 上传图片到微信服务器

**设计思路**：
- **为什么还要上传到微信？** 公众号文章只能显示 `mmbiz.qpic.cn` 域名的图片，外部图片会被过滤
- **为什么有两个接口？** 封面图和文章内图片的处理方式不同
- **为什么 access_token 要每次获取？** 有效期只有 2 小时，不能缓存

**重要**：公众号文章只能显示微信域名的图片！

```python
import os
import requests

# 1. 获取 access_token（有效期 2 小时）
token_resp = requests.get(
    "https://api.weixin.qq.com/cgi-bin/token",
    params={
        "grant_type": "client_credential",
        "appid": os.environ["WECHAT_APPID"],
        "secret": os.environ["WECHAT_SECRET"]
    }
)
access_token = token_resp.json()["access_token"]

# 2. 上传封面图（永久素材接口，返回 media_id）
#    用于草稿的 thumb_media_id 字段
with open("/tmp/wechat_cover.png", "rb") as f:
    thumb_resp = requests.post(
        f"https://api.weixin.qq.com/cgi-bin/material/add_material"
        f"?access_token={access_token}&type=image",
        files={"media": ("cover.png", f, "image/png")}
    )
thumb_media_id = thumb_resp.json()["media_id"]

# 3. 上传文章内配图（图文消息内图片接口，返回 URL）
#    返回的 URL 可以直接嵌入 HTML
with open("/tmp/wechat_img1.png", "rb") as f:
    img_resp = requests.post(
        f"https://api.weixin.qq.com/cgi-bin/media/uploadimg"
        f"?access_token={access_token}",
        files={"media": ("img1.png", f, "image/png")}
    )
img1_url = img_resp.json()["url"]
# 返回: http://mmbiz.qpic.cn/sz_mmbiz_png/...
```

**两个接口的区别**：

| 接口 | 用途 | 返回值 | 使用场景 |
|------|------|--------|----------|
| `/material/add_material` | 永久素材 | media_id | 封面图（thumb_media_id） |
| `/media/uploadimg` | 图文消息内图片 | mmbiz URL | 文章内嵌图片 |

**为什么这样设计？**
- 封面图需要 media_id 是因为草稿 API 要求用 ID 引用
- 文章内图片需要 URL 是因为 HTML 里用 `<img src="">` 引用

---

### Step 6: 转换 HTML 并发布草稿

**设计思路**：
- **为什么要转 HTML？** 公众号不支持 Markdown，只接受 HTML
- **为什么用内联 CSS？** 公众号会过滤 `<style>` 标签，只有内联样式才生效
- **为什么 ensure_ascii=False？** 否则中文会变成 `\uXXXX` 编码，微信无法正确显示

```python
import json

# 1. 构建 HTML（使用微信返回的图片 URL）
#    所有样式必须内联，不能用 class
html_content = f'''
<section style="font-family: -apple-system, sans-serif; line-height: 1.8; color: #333; padding: 15px;">
  <p style="margin-bottom: 20px;">段落内容</p>

  <h2 style="border-bottom: 1px solid #eee; padding-bottom: 8px;">标题</h2>

  <p style="text-align: center; margin: 25px 0;">
    <img src="{img1_url}" style="max-width: 100%; border-radius: 6px;">
  </p>

  <blockquote style="background: #f6f8fa; border-left: 4px solid #ddd; padding: 12px 16px;">
    引用内容
  </blockquote>
</section>
'''

# 2. 构建草稿数据
draft_data = {
    "articles": [{
        "title": "文章标题（不超过21个中文字符）",
        "digest": "文章摘要（会显示在分享卡片上）",
        "content": html_content,
        "thumb_media_id": thumb_media_id,  # 封面图 ID
        "need_open_comment": 1,            # 开启评论
        "only_fans_can_comment": 0         # 所有人可评论
    }]
}

# 3. 发布草稿（关键：ensure_ascii=False）
response = requests.post(
    f"https://api.weixin.qq.com/cgi-bin/draft/add?access_token={access_token}",
    data=json.dumps(draft_data, ensure_ascii=False).encode('utf-8'),
    headers={"Content-Type": "application/json; charset=utf-8"}
)
result = response.json()
# 成功返回: {"media_id": "草稿ID"}
```

**HTML 样式要点**：
- 所有样式必须内联（`style="..."`）
- 图片加 `max-width: 100%` 防止溢出
- 使用系统字体栈保证跨平台一致性
- 行高 1.8-2.0 提升阅读体验

**常见错误**：
- 中文乱码？→ 检查 `ensure_ascii=False`
- 样式不生效？→ 检查是否用了内联样式
- 图片不显示？→ 检查是否用了微信返回的 URL

---

### Step 7: 提示用户检查

**设计思路**：
- **为什么要提示检查？** 自动发布的是草稿，需要人工确认后才能正式发布
- **为什么要输出 R2 链接？** 方便用户在其他平台复用图片
- **为什么要输出草稿 ID？** 方便后续通过 API 操作（如删除、修改）

发布完成后，输出：

```
✅ 发布完成！

📝 文章信息
- 标题：xxx
- 摘要：xxx
- 风格：xxx

📤 公众号
- 草稿 ID：xxx
- 请前往微信公众号后台检查文章：https://mp.weixin.qq.com

⚠️ 检查要点：
1. 图片是否正常显示
2. 排版是否正确
3. 标题和摘要是否合适
4. 确认无误后点击"发布"
```

---

## CSS 风格配置

| 风格 ID | 名称 | 标题色 | 正文色 | 引用背景 |
|---------|------|--------|--------|----------|
| `purple` | 紫色经典 | #8064a9 | #444444 | #f4f2f9 |
| `orangeheart` | 橙心暖色 | #ef7060 | #000000 | #fff5f5 |
| `github` | GitHub风格 | #333333 | #333333 | #f6f8fa |

详细配置见 [styles.json](./styles.json)

---

## 参考资料

- `references/imagen-api-notes.md` — Imagen API 可用模型列表、参数限制、中文乱码问题及解决方案
- `references/architecture-evolution-pattern.md` — 传统单体→分布式→微服务三阶段演进路径，含各阶段核心内容、触发条件、工期要点（用于架构类文章写作）
- `references/blog-index-infrastructure.md` — seagaruda 博客主页基础架构：blog-index 仓库分支规则、sync-posts workflow、前端语言路由逻辑、/api/wechat-rss serverless function、排障 SOP
- `references/article-revision-workflow.md` — 修改已发布草稿的完整流程：session_search 还原原文、插入新节的位置原则、用户提供真实照片时的替换流程
- `references/real-photo-crop-workflow.md` — 用户提供真实照片时的裁图工作流：vision-guided 迭代裁切、微博/抖音截图 UI 去除、各图位置的推荐比例
- `references/wechat-draft-api-limits.md` — draft/add 接口各字段实测字节上限（title/author/digest）、错误码说明、调试策略、API 调用频率陷阱

---

## 注意事项

1. **图片语言**：中文文章用中文配字，英文文章用英文配字
2. **图片域名**：公众号只能显示 mmbiz.qpic.cn 域名的图片
3. **中文编码**：JSON 必须用 `ensure_ascii=False`
4. **标题长度**：≤ 63 字节（≤ 21个汉字）。超长标题只能在微信后台手动编辑，`draft/add` 和 `draft/update` 均受限。详见 `references/wechat-draft-api-limits.md`
- **access_token**：有效期 2 小时，每次需重新获取。**图片上传和草稿发布之间若有较长操作（如生成多张图、反复修改脚本），token 极可能过期。发布草稿的脚本应始终自己重新获取 token，不要复用图片上传时拿到的 token。**
6. **定时任务**：自动运行时不要提问，直接按参数/默认值执行

## 数据引用质量规范（用户素材类文章）

当文章依赖外部数据（保有量、事故数、行业统计等）时，**发布前必须做数据可信度审查**，否则会出现无来源数据混入正文、被用户当场质疑的情况。

### 数据分级标准

| 等级 | 标志 | 处理方式 |
|------|------|---------|
| ✅ 可信 | 官方机构发布、原文明确引用、国家标准 | 直接引用，可附来源 |
| ⚠️ 存疑 | 行业白皮书、地方媒体报道、范围估算 | 软化措辞，用"据报道""报告显示" |
| ❌ 无来源 | 子任务推断、无法追溯来源 | 删除，改用逻辑推导替代 |

### 常见陷阱

- **子任务搜索数据不等于已核实数据**：delegate_task 返回的数据可能是模型训练知识而非真实搜索结果，需判断是否有可验证的官方来源。
- **具体数字比模糊表述风险更高**：例如"停车位缺口200万个"这类精确数字，若无官方文件支撑，不如改为"停车需求远超现有供给"。
- **行业/城市现状要核实**：不要假设某个行业模式已大规模落地。本次会话教训：撰写时假设"共享电动车已在广深大规模运营"，被用户纠正——实际情况恰恰相反，广深政策禁止了共享投放，才导致私人电动车泛滥。事实与论点方向完全相反，属于严重错误。

### 发布前数据审查清单

```
□ 每条引用数据是否有明确来源机构和时间？
□ 来源是官方机构、权威报告，还是子任务推断？
□ 有没有对城市现状、行业现状的假设需要核实？
□ 存疑数据是否已软化措辞或删除？
□ 计算推导数据是否标注为"测算值"？
```
7. **微信链接无法抓取**：browser 工具或 delegate_task 均无法抓取 mp.weixin.qq.com 文章内容（登录墙 + 反爬）。用户提供微信链接时，直接请用户粘贴原文，不要尝试抓取。
8. **已发布草稿不要试图修改，直接重发**：微信草稿 API 没有可靠的「更新内容」接口。需要修改已发布草稿时，正确做法是：重新生成完整 HTML + 配图 → 调用 `draft/add` 发布新草稿，旧草稿由用户手动删除。
9. **文章恢复模式**：用户要求修改之前发布的文章时，先用 `session_search` 找到原文所在会话，从摘要中还原完整结构，再从头重写全文 + 整合新内容。不要假设本地有缓存文件，直接重建比修补更可靠。
10. **用户提供真实照片时优先使用**：如果用户发来真实拍摄的配图，优先用真实照片替换 AI 生成图片。真实场景照片的纪实感和说服力远强于 AI 生成图。上传流程不变（`/media/uploadimg` 接口）。

详见 `references/data-verification-rules.md`
