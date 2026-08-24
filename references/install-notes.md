# 本机安装记录（2026-06-01）

## 环境
- OS: Debian 12, user: zhp
- Hermes profile: lingwen
- 系统 HOME: `$HOME`
- Hermes terminal 里的 `$HOME`: `$HOME/.hermes/profiles/lingwen/home`（虚拟路径，≠ 系统 HOME）

## 安装步骤

### 1. 克隆仓库
```bash
# 必须用绝对路径，不能用 ~ （Hermes 环境里 ~ 是虚拟路径）
git clone https://github.com/seagaruda/wechat-ai-publisher.git \
  --branch nano-banana-Pic --single-branch \
  $HOME/.hermes/profiles/lingwen/skills/wechat-ai-publisher
```

### 2. 安装 uv
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
# 安装到 $HOME/.local/bin/uv
# 系统 PATH 里没有，scripts.sh 已在开头加了 export PATH="$HOME/.local/bin:$PATH"
```

### 3. 创建 nano-banana-pro shim
```bash
mkdir -p $HOME/.npm-global/lib/node_modules/openclaw/skills/nano-banana-pro/scripts/
# 复制 scripts/nano-banana-pro-shim.py 到上述目录的 generate_image.py
cp $HOME/.hermes/profiles/lingwen/skills/wechat-ai-publisher/scripts/nano-banana-pro-shim.py \
   $HOME/.npm-global/lib/node_modules/openclaw/skills/nano-banana-pro/scripts/generate_image.py
```

### 4. 配置 .env
```bash
cp $HOME/.hermes/profiles/lingwen/skills/wechat-ai-publisher/.env.example \
   $HOME/.hermes/profiles/lingwen/skills/wechat-ai-publisher/.env
# 填入 WECHAT_APPID, WECHAT_SECRET, GEMINI_API_KEY, WECHAT_AUTHOR
```

### 5. 修改 scripts.sh（已完成）
在文件开头加了：
```bash
export PATH="$HOME/.local/bin:$PATH"
```

### 6. 微信 IP 白名单
本机出口 IP：`187.92.78.179`
操作：mp.weixin.qq.com → 设置与开发 → 基本配置 → IP白名单

---

## 调试记录

### 问题1：git clone 落到错误路径
- 原因：Hermes terminal 里 `~` = `$HOME/.hermes/profiles/lingwen/home`
- 修复：改用绝对路径 `$HOME/.hermes/profiles/lingwen/skills/`

### 问题2：Imagen API 404
- 错误：`models/imagen-3.0-generate-002 is not found for API version v1beta`
- 原因：模型已下线
- 修复：改用 `imagen-4.0-generate-001`
- 查询可用模型：
  ```python
  from google import genai
  client = genai.Client(api_key=os.environ['GEMINI_API_KEY'])
  for m in client.models.list():
      if 'image' in m.name.lower() or 'imagen' in m.name.lower():
          print(m.name)
  ```
  2026-06 可用：`imagen-4.0-generate-001`, `imagen-4.0-ultra-generate-001`, `imagen-4.0-fast-generate-001`

### 问题3：Imagen API 400 safety_filter_level
- 错误：`Only block_low_and_above is supported for safetySetting`
- 修复：`safety_filter_level="BLOCK_LOW_AND_ABOVE"`（唯一接受的值）

### 问题4：Imagen API 503 偶发
- 错误：`Image generation failed with the following error: Fail to execute model for flow_id`
- 原因：服务端临时故障
- 修复：`sleep 5` 后重试，通常成功

### 问题5：微信 API 40164 IP 白名单
- 错误：`invalid ip 187.92.78.179, not in whitelist`
- 修复：在微信公众平台后台添加该 IP 到白名单

### 问题6：调用 scripts.sh 时 HOME 路径错误
- 原因：scripts.sh 里用 `$HOME` 定位 nano-banana-pro 脚本，但 Hermes 环境 HOME 是虚拟路径
- 修复：在 terminal() 调用里显式 `export HOME="$HOME"` 再 source scripts.sh
