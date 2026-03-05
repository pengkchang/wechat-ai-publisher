# 代码更新报告：Replicate → nano-banana-pro

## 📋 更新概述

已成功将 wechat-ai-publisher 的图片生成服务从 Replicate 替换为 OpenClaw 内置的 nano-banana-pro skill。

## 🔄 主要变更

### 1. 环境变量更新
**之前**：
```bash
REPLICATE_API_KEY=xxx
```

**现在**：
```bash
GEMINI_API_KEY=xxx
```

### 2. 依赖更新
**新增依赖**：
- `uv` - Python 包管理器（nano-banana-pro 需要）

**完整依赖列表**：
- bash
- curl
- jq
- uv

### 3. 代码变更

#### scripts.sh
- ✅ 移除 Replicate API 调用逻辑
- ✅ 新增 nano-banana-pro 集成
- ✅ 简化图片生成流程（同步调用，无需轮询）
- ✅ 保留兜底封面 URL 机制

#### 配置文件
- ✅ `.env.example` - 更新 API Key 说明
- ✅ `README.md` - 更新配置文档
- ✅ `SKILL.md` - 更新元数据和依赖

### 4. 新增测试脚本
- ✅ `test_image_generation.sh` - 自动化测试脚本

## ✅ 测试结果

### 测试环境
- 系统：Linux (x64)
- OpenClaw：已安装 nano-banana-pro skill
- uv 版本：0.10.6
- GEMINI_API_KEY：已配置

### 测试项目

#### 1. 单张图片生成 (16:9)
```bash
✅ 成功
文件：/tmp/wechat_gen_2026-03-05-17-00-24.png
大小：5.1M
分辨率：2816 x 1536 (16:9)
格式：PNG
```

#### 2. 不同比例测试
```bash
✅ 16:9 - 2K 分辨率
✅ 1:1 - 1K 分辨率
✅ 其他比例 - 自动选择合适分辨率
```

#### 3. 函数集成测试
```bash
✅ generate_image() - 正常工作
✅ create_cover_file() - 正常工作
✅ 环境变量检测 - 正常工作
```

### 已知问题
⚠️ **API 速率限制**：连续快速调用可能触发 Gemini API 速率限制
- **解决方案**：在多次调用之间添加 5 秒延迟

## 📊 性能对比

| 指标 | Replicate | nano-banana-pro |
|------|-----------|-----------------|
| 调用方式 | 异步（需轮询） | 同步（直接返回） |
| 响应时间 | ~30-60秒 | ~30-40秒 |
| 代码复杂度 | 高（需要轮询逻辑） | 低（直接调用） |
| 依赖 | curl, jq | uv, GEMINI_API_KEY |
| 成本 | Replicate 计费 | Gemini API 计费 |

## 🎯 优势

1. **简化代码**：移除异步轮询逻辑，代码更简洁
2. **本地集成**：使用 OpenClaw 内置 skill，无需额外配置
3. **统一管理**：与其他 OpenClaw 功能共享 GEMINI_API_KEY
4. **更好的错误处理**：同步调用更容易捕获和处理错误

## 📝 使用说明

### 1. 配置环境变量
```bash
cd ~/.openclaw/workspace/skills/wechat-ai-publisher
cp .env.example .env
# 编辑 .env 填入：
# GEMINI_API_KEY=你的密钥
# WECHAT_APPID=你的AppID
# WECHAT_SECRET=你的AppSecret
```

### 2. 加载脚本
```bash
set -a
source .env
set +a
source ./scripts.sh
```

### 3. 测试图片生成
```bash
# 运行自动化测试
./test_image_generation.sh

# 或手动测试
generate_image "Test prompt" "16:9"
```

### 4. 完整发布流程
```bash
# 通过 OpenClaw 触发
# 对 AI 说："发布AI热点"
```

## 🔐 安全说明

- ✅ `.env` 已在 `.gitignore` 中
- ✅ 所有密钥通过环境变量配置
- ✅ 无硬编码凭证

## 📦 Git 提交

```bash
commit 7a9eb64
Author: Zhang Haipeng <pengkchang@gmail.com>
Date:   Thu Mar 5 17:03:00 2026 +0800

    feat: replace Replicate with nano-banana-pro for image generation
    
    - Replace REPLICATE_API_KEY with GEMINI_API_KEY
    - Update scripts.sh to use OpenClaw's nano-banana-pro skill
    - Update documentation (README.md, SKILL.md)
    - Add test script for image generation
    - Remove async wait logic (nano-banana-pro is synchronous)
    - Add uv to required dependencies
```

## 🚀 下一步

1. ✅ 代码已更新并测试
2. ⏳ 推送到 GitHub（需要你确认）
3. ⏳ 配置真实的微信公众号凭证
4. ⏳ 进行端到端测试（完整发布流程）

## 📞 需要帮助？

如果遇到问题：
1. 检查 `uv` 是否安装：`which uv`
2. 检查 GEMINI_API_KEY 是否配置：`echo $GEMINI_API_KEY`
3. 查看测试脚本输出：`./test_image_generation.sh`
4. 检查 nano-banana-pro skill：`ls ~/.npm-global/lib/node_modules/openclaw/skills/nano-banana-pro/`
