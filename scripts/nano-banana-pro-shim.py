#!/usr/bin/env python3
"""
nano-banana-pro shim: Gemini Imagen4 image generation
Drop-in replacement for OpenClaw's nano-banana-pro skill.

Deploy to:
  $HOME/.npm-global/lib/node_modules/openclaw/skills/nano-banana-pro/scripts/generate_image.py

Usage (via uv run):
  uv run generate_image.py --prompt "..." --filename "/tmp/out.png" --resolution "1K"

Verified working: 2026-06
  - Model: imagen-4.0-generate-001
  - safety_filter_level: BLOCK_LOW_AND_ABOVE (only accepted value)
  - aspect_ratio: 16:9 | 9:16 | 1:1 | 4:3 | 3:4
"""

# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "google-genai>=1.0.0",
#   "Pillow>=10.0.0",
# ]
# ///

import argparse
import os
import sys
from pathlib import Path


def parse_args():
    parser = argparse.ArgumentParser(description="Generate image using Gemini Imagen4")
    parser.add_argument("--prompt", required=True, help="Image generation prompt")
    parser.add_argument("--filename", required=True, help="Output file path")
    parser.add_argument("--resolution", default="1K", choices=["1K", "2K"],
                        help="Image resolution (1K=1024px, 2K=2048px)")
    parser.add_argument("--aspect-ratio", default="16:9",
                        help="Aspect ratio (e.g. 16:9, 1:1, 4:3, 9:16, 3:4)")
    return parser.parse_args()


def get_aspect_ratio_str(aspect_ratio: str) -> str:
    mapping = {
        "16:9": "16:9",
        "9:16": "9:16",
        "1:1": "1:1",
        "4:3": "4:3",
        "3:4": "3:4",
    }
    return mapping.get(aspect_ratio, "16:9")


def main():
    args = parse_args()

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY environment variable not set", file=sys.stderr)
        sys.exit(1)

    try:
        from google import genai
        from google.genai import types
    except ImportError:
        print("ERROR: google-genai not installed. Run: uv pip install google-genai", file=sys.stderr)
        sys.exit(1)

    client = genai.Client(api_key=api_key)
    aspect_ratio = get_aspect_ratio_str(args.aspect_ratio)

    print(f"Generating image: {args.prompt[:80]}...", file=sys.stderr)
    print(f"Resolution: {args.resolution}, Aspect ratio: {aspect_ratio}", file=sys.stderr)

    try:
        response = client.models.generate_images(
            model="imagen-4.0-generate-001",
            prompt=args.prompt,
            config=types.GenerateImagesConfig(
                number_of_images=1,
                aspect_ratio=aspect_ratio,
                # NOTE: Only "BLOCK_LOW_AND_ABOVE" is accepted. Other values → 400.
                safety_filter_level="BLOCK_LOW_AND_ABOVE",
                person_generation="ALLOW_ADULT",
            ),
        )
    except Exception as e:
        print(f"ERROR: Image generation failed: {e}", file=sys.stderr)
        sys.exit(1)

    if not response.generated_images:
        print("ERROR: No images generated", file=sys.stderr)
        sys.exit(1)

    output_path = Path(args.filename)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    image_data = response.generated_images[0].image.image_bytes
    with open(output_path, "wb") as f:
        f.write(image_data)

    print(f"Image saved to: {output_path}", file=sys.stderr)
    print(f"Size: {output_path.stat().st_size / 1024 / 1024:.1f}M", file=sys.stderr)


if __name__ == "__main__":
    main()
