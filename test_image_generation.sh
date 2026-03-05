#!/bin/bash
# 测试图片生成功能

set -e

echo "=== 测试 nano-banana-pro 图片生成 ==="

# 加载环境变量
cd "$(dirname "$0")"
set -a
source .env
set +a

# 加载脚本
source ./scripts.sh > /dev/null 2>&1

echo ""
echo "测试 1: 生成单张图片 (16:9)"
image1=$(generate_image "A modern AI technology illustration" "16:9")
if [[ -f "$image1" ]]; then
    echo "✅ 成功: $image1"
    ls -lh "$image1"
    file "$image1"
else
    echo "❌ 失败: 图片文件不存在"
    exit 1
fi

echo ""
echo "等待 5 秒避免速率限制..."
sleep 5

echo ""
echo "测试 2: 生成封面图"
cover=$(create_cover_file "AI news cover image, tech style" "test_$(date +%s)")
if [[ -f "$cover" ]]; then
    echo "✅ 成功: $cover"
    ls -lh "$cover"
else
    echo "❌ 失败: 封面图生成失败"
    exit 1
fi

echo ""
echo "等待 5 秒..."
sleep 5

echo ""
echo "测试 3: 测试不同比例"
image2=$(generate_image "Square test image" "1:1")
if [[ -f "$image2" ]]; then
    echo "✅ 成功: $image2"
    ls -lh "$image2"
else
    echo "❌ 失败"
    exit 1
fi

echo ""
echo "=== 所有测试通过 ==="
echo ""
echo "清理测试文件..."
rm -f "$image1" "$cover" "$image2"
echo "完成！"
