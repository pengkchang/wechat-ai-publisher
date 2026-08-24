#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""独立生成脚本：直接从命令行参数生成单张图片。"""
import sys, os
from google import genai
from google.genai import types

prompt, aspect, out = sys.argv[1], sys.argv[2], sys.argv[3]
c = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
img_cfg = types.ImageConfig(aspect_ratio=aspect)
cfg = types.GenerateContentConfig(response_modalities=["IMAGE"], image_config=img_cfg)
resp = c.models.generate_content(model="gemini-3.1-flash-image", config=cfg, contents=prompt)
for part in resp.candidates[0].content.parts:
    if part.inline_data:
        with open(out, "wb") as f:
            f.write(part.inline_data.data)
        print("OK", out, len(part.inline_data.data))
        sys.exit(0)
print("NO_IMAGE")
sys.exit(1)