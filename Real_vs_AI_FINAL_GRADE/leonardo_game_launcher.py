
from __future__ import annotations

import base64
import io
import json
import os
import re
import time
import webbrowser
from threading import Timer
from typing import Any, Dict

import requests
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from PIL import Image, ImageOps

LEONARDO_API_KEY = "a9a1fd88-c93d-4aee-8cb3-e760496e32b5"

APP_PORT = 8790
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
GAME_FILE = "game_real_vs_ai_leonardo_proxy.html"

app = Flask(__name__, static_folder=BASE_DIR)
CORS(app)


def split_data_url(data_url: str) -> tuple[str, str]:
    match = re.match(r"^data:(.*?);base64,(.*)$", data_url or "", flags=re.S)
    if not match:
        raise ValueError("Expected uploaded image as a data URL.")
    return match.group(1), match.group(2)


def make_upload_bytes(data_url: str, width: int = 768, height: int = 576) -> tuple[bytes, str]:
    mime, b64 = split_data_url(data_url)
    raw = base64.b64decode(b64)

    img = Image.open(io.BytesIO(raw)).convert("RGB")
    img = ImageOps.exif_transpose(img)
    img.thumbnail((width, height), Image.LANCZOS)

    canvas = Image.new("RGB", (width, height), (16, 16, 20))
    x = (width - img.width) // 2
    y = (height - img.height) // 2
    canvas.paste(img, (x, y))

    out = io.BytesIO()
    canvas.save(out, format="JPEG", quality=92)
    return out.getvalue(), "jpg"


def leonardo_headers(json_content: bool = True) -> Dict[str, str]:
    headers = {"Authorization": f"Bearer {LEONARDO_API_KEY}"}
    if json_content:
        headers["Content-Type"] = "application/json"
    return headers


def upload_image_to_leonardo(data_url: str) -> str:
    image_bytes, ext = make_upload_bytes(data_url)

    init_res = requests.post(
        "https://cloud.leonardo.ai/api/rest/v1/init-image",
        headers=leonardo_headers(),
        json={"extension": ext},
        timeout=60,
    )

    if not init_res.ok:
        raise RuntimeError(f"Leonardo init-image failed {init_res.status_code}: {init_res.text[:1000]}")

    init_data = init_res.json()
    upload_data = init_data.get("uploadInitImage") or {}

    upload_url = upload_data.get("url")
    fields = upload_data.get("fields")
    image_id = upload_data.get("id")

    if isinstance(fields, str):
        fields = json.loads(fields)

    if not upload_url or not fields or not image_id:
        raise RuntimeError(f"Leonardo returned invalid upload data: {init_data}")

    files = {"file": ("reference.jpg", image_bytes, "image/jpeg")}
    upload_res = requests.post(upload_url, data=fields, files=files, timeout=120)

    if not upload_res.ok:
        raise RuntimeError(f"Leonardo signed upload failed {upload_res.status_code}: {upload_res.text[:1000]}")

    return image_id


def generate_with_leonardo(init_image_id: str) -> str:
    prompt = (
        "Create a brand new photorealistic AI-generated image inspired by the uploaded reference photo. "
        "Use the reference only for broad subject category, composition, lighting direction, camera angle, color mood, and environment. "
        "Do not copy the exact photo. Do not create a warped duplicate. Do not create a simple filter. "
        "Make a new realistic professional photograph from the same general scene type, similar enough for a Real vs AI guessing game, "
        "but clearly generated from scratch with natural details, realistic textures, and believable variation."
    )

    payload = {
        "prompt": prompt,
        "negative_prompt": (
            "distorted duplicate, clone, copy, filter, recolor, oversaturated, warped, melted, blurry, cartoon, anime, "
            "illustration, plastic texture, low quality, artifacts"
        ),

        # Strict Leonardo documented image-to-image params:
        # init_image_id = uploaded init image ID
        # init_strength = how strongly the result should follow the reference image
        "init_image_id": init_image_id,
        "init_strength": 0.18,

        "width": 768,
        "height": 576,
        "num_images": 1,
        "guidance_scale": 7,
        "scheduler": "LEONARDO",
        "alchemy": True,
        "presetStyle": "PHOTOGRAPHY",
        "public": False,
    }

    gen_res = requests.post(
        "https://cloud.leonardo.ai/api/rest/v1/generations",
        headers=leonardo_headers(),
        json=payload,
        timeout=60,
    )

    if not gen_res.ok:
        raise RuntimeError(f"Leonardo generation start failed {gen_res.status_code}: {gen_res.text[:1000]} | Payload keys sent: {list(payload.keys())}")

    gen_data = gen_res.json()
    generation_id = (gen_data.get("sdGenerationJob") or {}).get("generationId")

    if not generation_id:
        raise RuntimeError(f"Leonardo did not return a generation ID: {gen_data}")

    for _ in range(60):
        time.sleep(3)

        poll_res = requests.get(
            f"https://cloud.leonardo.ai/api/rest/v1/generations/{generation_id}",
            headers=leonardo_headers(json_content=False),
            timeout=60,
        )

        if not poll_res.ok:
            raise RuntimeError(f"Leonardo polling failed {poll_res.status_code}: {poll_res.text[:1000]}")

        poll_data = poll_res.json()
        images = ((poll_data.get("generations_by_pk") or {}).get("generated_images") or [])

        if images and images[0].get("url"):
            return images[0]["url"]

    raise RuntimeError("Leonardo generation timed out.")


@app.get("/")
def index():
    return send_from_directory(BASE_DIR, GAME_FILE)


@app.get("/AI-StudentAssociation_logo.png")
def logo():
    return send_from_directory(BASE_DIR, "AI-StudentAssociation_logo.png")


@app.get("/health")
def health():
    return jsonify({"server": "ok", "mode": "leonardo-local-proxy"})


@app.post("/generate-leonardo-twin")
def generate_leonardo_twin():
    try:
        data: Dict[str, Any] = request.get_json(force=True) or {}
        data_url = data.get("image")
        if not data_url:
            return jsonify({"error": "No image was uploaded."}), 400

        init_image_id = upload_image_to_leonardo(data_url)
        image_url = generate_with_leonardo(init_image_id)

        return jsonify({"imageUrl": image_url})

    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


def open_browser():
    webbrowser.open(f"http://127.0.0.1:{APP_PORT}/")


if __name__ == "__main__":
    print("=" * 70)
    print("REAL VS AI — LEONARDO LOCAL PROXY")
    print("=" * 70)
    print(f"Game URL: http://127.0.0.1:{APP_PORT}/")
    print("Keep this window open while playing.")
    print("=" * 70)
    Timer(1.0, open_browser).start()
    app.run(host="127.0.0.1", port=APP_PORT, debug=False)
