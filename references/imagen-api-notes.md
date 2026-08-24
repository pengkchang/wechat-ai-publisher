# Imagen API 使用笔记（Gemini / nano-banana-pro）

## 可用模型（2026-06）

通过 `client.models.list()` 查询到的图片生成模型：

```
models/imagen-4.0-generate-001       ← 推荐使用
models/imagen-4.0-ultra-generate-001
models/imagen-4.0-fast-generate-001
models/gemini-2.5-flash-image
models/gemini-3-pro-image-preview
models/gemini-3.1-flash-image-preview
```

`imagen-3.0-generate-002` 已下线，调用返回 404。

## 已知 API 参数限制

- `safety_filter_level`：只支持 `"BLOCK_LOW_AND_ABOVE"`，其他值（如 `"BLOCK_ONLY_HIGH"`）返回 400 INVALID_ARGUMENT。
- `person_generation`：`"ALLOW_ADULT"` 可用。

## 中文文字乱码问题

Imagen 4 **无法可靠生成有意义的中文文字**。Prompt 中要求"中文标注"会导致图片里出现随机汉字拼凑的乱码。

**解决方案：Prompt 只描述视觉内容，不要求生成任何文字。**

❌ 错误示例：`"流程图，中文标注，简体中文文字"`  
✅ 正确示例：`"flowchart diagram showing server nodes connected by load balancer, blue tech style, clean flat design"`

## 503 UNAVAILABLE 错误

偶发，重试即可。通常是模型后端临时不可用。建议在多图生成时每次调用间隔 5 秒。
