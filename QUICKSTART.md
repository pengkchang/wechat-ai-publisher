# 快速开始指南

## 前置条件

✅ 已安装：
- OpenClaw
- nano-banana-pro skill
- uv (通过 brew 安装)

## 5 分钟快速配置

### 1. 配置环境变量 (2分钟)

```bash
cd ~/.openclaw/workspace/skills/wechat-ai-publisher
cp .env.example .env
nano .env
```

填入以下信息：
```bash
WECHAT_APPID=你的公众号AppID
WECHAT_SECRET=你的公众号AppSecret
GEMINI_API_KEY=你的Gemini密钥
WECHAT_AUTHOR="你的名字"
```

### 2. 测试图片生成 (1分钟)

```bash
./test_image_generation.sh
```

看到 "所有测试通过" 即可。

### 3. 手动触发一次 (2分钟)

对 OpenClaw 说：
```
发布AI热点；主题=AI工具；风格=github；配图=封面+2张
```

等待完成后，去微信公众号后台查看草稿。

## 常见问题

### Q: 图片生成失败？
A: 检查 GEMINI_API_KEY 是否正确：
```bash
echo $GEMINI_API_KEY
```

### Q: 找不到 uv 命令？
A: 安装 uv：
```bash
brew install uv
```

### Q: 微信 API 调用失败？
A: 检查 AppID 和 AppSecret 是否正确，以及 IP 白名单配置。

### Q: 连续生成图片失败？
A: Gemini API 有速率限制，在调用之间添加延迟：
```bash
sleep 5
```

## 自动化发布

设置每天 09:00 自动发布：

```bash
openclaw cron add \
  --name "wechat-ai-daily" \
  --cron "0 9 * * *" \
  --tz "Asia/Shanghai" \
  --session isolated \
  --message "发布AI热点；不要提问，直接执行"
```

查看定时任务：
```bash
openclaw cron list
```

## 技术支持

- 查看完整文档：`README.md`
- 查看更新报告：`UPDATE_REPORT.md`
- 查看技能说明：`SKILL.md`
