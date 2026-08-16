import base64
import io
import json
import os
from datetime import date

import gradio as gr
import openai
from dotenv import load_dotenv
from PIL import Image

from scripts.main import MODEL_NAME, client, process_audio_request, process_request


load_dotenv()

OPENAI_IMAGE_API_KEY = os.getenv("OPENAI_IMAGE_API_KEY")
APINEBULA_BASE_URL = "https://apinebula.ai/v1"
APINEBULA_IMAGE_MODEL = os.getenv("APINEBULA_IMAGE_MODEL", "gpt-image-2")
APINEBULA_IMAGE_QUALITY = os.getenv("APINEBULA_IMAGE_QUALITY", "medium")
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
INK_BACKGROUND_PATH = os.path.join(PROJECT_ROOT, "assets", "ink-mountain-background.png")
IMAGE_QUOTA_PATH = os.path.join(PROJECT_ROOT, "assets", "image_quota.json")
DAILY_IMAGE_LIMIT = 5

with open(INK_BACKGROUND_PATH, "rb") as background_file:
    INK_BACKGROUND_DATA_URL = (
        "data:image/png;base64," + base64.b64encode(background_file.read()).decode("ascii")
    )


METEOR_CSS = """
    :root {
        --ink: #071326;
        --indigo: #102a4e;
        --moon: #f4dfad;
        --gold: #d9a441;
        --vermilion: #b94c3b;
    }
    html, body {
        min-height: 100%;
        background:
            radial-gradient(circle at 75% 18%, rgba(255, 252, 239, 0.38) 0 4%, transparent 20%),
            linear-gradient(110deg, rgba(255, 252, 244, 0.20), rgba(244, 239, 224, 0.08)),
            url('__INK_BACKGROUND_DATA_URL__') center / cover fixed !important;
        overflow-x: hidden !important;
    }
    body::before {
        content: "";
        position: fixed;
        inset: 0;
        z-index: 0;
        pointer-events: none;
        opacity: 0.16;
        background-image:
            repeating-radial-gradient(ellipse at 12% 78%, transparent 0 24px, rgba(188, 207, 218, 0.16) 26px 27px, transparent 29px 62px),
            repeating-radial-gradient(ellipse at 83% 65%, transparent 0 31px, rgba(185, 206, 216, 0.12) 33px 34px, transparent 36px 75px);
        filter: blur(1px);
    }
    body::after {
        content: "";
        position: fixed;
        inset: -24px;
        z-index: 0;
        pointer-events: none;
        background:
            radial-gradient(ellipse at center, rgba(255, 253, 244, 0.08) 15%, rgba(217, 210, 192, 0.16) 100%),
            url('__INK_BACKGROUND_DATA_URL__') center / cover;
        filter: blur(10px) saturate(0.86) contrast(0.96);
        opacity: 0.22;
        transform: scale(1.035);
    }
    #three-meteor-background {
        position: fixed;
        inset: 0;
        z-index: 1;
        pointer-events: none;
        overflow: hidden;
    }
    #three-meteor-background canvas {
        position: absolute;
        inset: 0;
        width: 100% !important;
        height: 100% !important;
    }
    .gradio-container {
        position: relative !important;
        z-index: 2 !important;
        background: transparent !important;
        color: #2e332f !important;
        font-family: -apple-system, "SF Pro Text", "PingFang SC", "Noto Sans SC", sans-serif !important;
        text-wrap: pretty;
    }
    gradio-app {
        background: transparent !important;
    }
    .gradio-container .block,
    .gradio-container .form,
    .gradio-container .panel,
    .gradio-container .tabitem {
        background: linear-gradient(135deg, rgba(255, 253, 246, 0.72), rgba(244, 240, 228, 0.52)) !important;
        border-color: rgba(115, 107, 84, 0.25) !important;
        backdrop-filter: blur(10px) saturate(0.82);
    }
    .gradio-container .image-container,
    .gradio-container .empty,
    .gradio-container .wrap {
        background-color: rgba(255, 253, 246, 0.42) !important;
    }
    .gradio-container .prose,
    .gradio-container label,
    .gradio-container h1,
    .gradio-container h2,
    .gradio-container h3,
    .gradio-container p,
    .gradio-container span {
        color: #2e332f !important;
        line-height: 1.75 !important;
    }
    .gradio-container textarea,
    .gradio-container input {
        background: rgba(255, 253, 246, 0.58) !important;
        color: #29352f !important;
        border-color: rgba(115, 107, 84, 0.34) !important;
    }
    .gradio-container button[role="tab"],
    .gradio-container button[role="tab"] *,
    .gradio-container .tab-nav button,
    .gradio-container .tab-nav button * {
        color: #3c423d !important;
        opacity: 1 !important;
    }
    .gradio-container label:has(input[value="中文"]) {
        background: rgba(185, 76, 59, 0.34) !important;
        border: 1px solid rgba(232, 154, 132, 0.74) !important;
    }
    .gradio-container label:has(input[value="中文"]) span {
        color: #ffe0a1 !important;
        font-weight: 700 !important;
    }
    .gradio-container label:has(input[value="English"]) {
        background: rgba(48, 113, 132, 0.30) !important;
        border: 1px solid rgba(135, 207, 211, 0.65) !important;
    }
    .gradio-container label:has(input[value="English"]) span {
        color: #c8f2ea !important;
        font-weight: 700 !important;
    }
    #pronunciation-microphone,
    #pronunciation-microphone * {
        position: relative;
        z-index: 10 !important;
        pointer-events: auto !important;
    }
    #pronunciation-microphone button {
        cursor: pointer !important;
        min-height: 48px;
    }
    #pronunciation-microphone input[type="file"] {
        pointer-events: auto !important;
    }
""".replace("__INK_BACKGROUND_DATA_URL__", INK_BACKGROUND_DATA_URL)

METEOR_JS = """
async () => {
    let container = document.getElementById("three-meteor-background");
    if (!container) {
        container = document.createElement("div");
        container.id = "three-meteor-background";
        container.setAttribute("aria-hidden", "true");
        document.body.prepend(container);
    }
    if (!container || window.__poetryMeteorBackground) return;
    window.__poetryMeteorBackground = true;

    const loadThree = () => new Promise((resolve, reject) => {
        if (window.THREE) return resolve();
        const script = document.createElement("script");
        script.src = "https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js";
        script.onload = resolve;
        script.onerror = reject;
        document.head.appendChild(script);
    });

    loadThree().then(() => {
        const scene = new THREE.Scene();
        const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
        const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
        renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
        container.appendChild(renderer.domElement);

        const stars = [];
        const starGeometry = new THREE.BufferGeometry();
        const positions = new Float32Array(700 * 3);
        const colors = new Float32Array(700 * 3);
        const sizes = new Float32Array(700);
        for (let index = 0; index < 700; index += 1) {
            positions[index * 3] = Math.random() * 2 - 1;
            positions[index * 3 + 1] = Math.random() * 2 - 1;
            positions[index * 3 + 2] = 0;
            const brightness = 0.45 + Math.random() * 0.55;
            colors[index * 3] = brightness;
            colors[index * 3 + 1] = brightness * 0.88;
            colors[index * 3 + 2] = brightness * 0.68;
            sizes[index] = 1 + Math.random() * 2.8;
            stars.push({ phase: Math.random() * Math.PI * 2, speed: 0.5 + Math.random() * 1.8 });
        }
        starGeometry.setAttribute("position", new THREE.BufferAttribute(positions, 3));
        starGeometry.setAttribute("color", new THREE.BufferAttribute(colors, 3));
        starGeometry.setAttribute("size", new THREE.BufferAttribute(sizes, 1));
        const starMaterial = new THREE.ShaderMaterial({
            transparent: true,
            vertexColors: true,
            uniforms: { time: { value: 0 } },
            vertexShader: `
                attribute float size;
                attribute vec3 color;
                varying vec3 vColor;
                uniform float time;
                void main() {
                    vColor = color;
                    float twinkle = 0.55 + 0.45 * sin(time * 1.7 + position.x * 41.0 + position.y * 17.0);
                    gl_PointSize = size * twinkle * 2.0;
                    gl_Position = vec4(position, 1.0);
                }
            `,
            fragmentShader: `
                varying vec3 vColor;
                void main() {
                    float d = length(gl_PointCoord - vec2(0.5));
                    float alpha = smoothstep(0.5, 0.0, d);
                    gl_FragColor = vec4(vColor, alpha);
                }
            `,
        });
        const starField = new THREE.Points(starGeometry, starMaterial);
        scene.add(starField);

        const meteors = [];
        const spawnMeteor = () => {
            const startX = 0.35 + Math.random() * 1.15;
            const startY = -0.1 + Math.random() * 1.15;
            const length = 0.18 + Math.random() * 0.30;
            const angle = Math.PI * (0.72 + Math.random() * 0.12);
            const dx = Math.cos(angle) * length;
            const dy = Math.sin(angle) * length;
            const geometry = new THREE.BufferGeometry().setFromPoints([
                new THREE.Vector3(startX, startY, 0),
                new THREE.Vector3(startX - dx, startY - dy, 0),
            ]);
            const material = new THREE.LineBasicMaterial({
                color: Math.random() > 0.45 ? 0xfff2c9 : 0xb9e7e9,
                transparent: true,
                opacity: 0,
                blending: THREE.AdditiveBlending,
            });
            const line = new THREE.Line(geometry, material);
            scene.add(line);
            meteors.push({
                line, material, x: startX, y: startY,
                vx: -0.72 - Math.random() * 0.55,
                vy: -0.42 - Math.random() * 0.40,
                age: 0, lifetime: 0.75 + Math.random() * 0.75,
            });
        };
        const scheduleMeteor = () => {
            window.setTimeout(() => {
                spawnMeteor();
                scheduleMeteor();
            }, 5500 + Math.random() * 5000);
        };
        scheduleMeteor();

        const resize = () => {
            renderer.setSize(window.innerWidth, window.innerHeight, false);
        };
        window.addEventListener("resize", resize);
        resize();

        let previous = performance.now();
        const animate = (now) => {
            const delta = Math.min((now - previous) / 1000, 0.05);
            previous = now;
            starMaterial.uniforms.time.value = now / 1000;
            for (let index = meteors.length - 1; index >= 0; index -= 1) {
                const meteor = meteors[index];
                meteor.age += delta;
                meteor.line.position.x += meteor.vx * delta;
                meteor.line.position.y += meteor.vy * delta;
                const progress = meteor.age / meteor.lifetime;
                meteor.material.opacity = Math.sin(Math.min(progress, 1) * Math.PI) * 0.95;
                if (progress >= 1) {
                    scene.remove(meteor.line);
                    meteor.line.geometry.dispose();
                    meteor.material.dispose();
                    meteors.splice(index, 1);
                }
            }
            renderer.render(scene, camera);
            window.requestAnimationFrame(animate);
        };
        window.requestAnimationFrame(animate);
    }).catch(() => {
        // CDN or WebGL failure: the CSS deep-blue gradient remains usable.
    });
"""


def get_today_image_count() -> int:
    """读取本地每日图片生成计数；日期变化时自动归零。"""
    today = date.today().isoformat()
    try:
        with open(IMAGE_QUOTA_PATH, "r", encoding="utf-8") as quota_file:
            quota = json.load(quota_file)
        if quota.get("date") == today:
            return int(quota.get("count", 0))
    except (FileNotFoundError, json.JSONDecodeError, OSError, ValueError):
        pass
    return 0


def record_image_generation() -> None:
    """记录一次成功的图片生成。"""
    with open(IMAGE_QUOTA_PATH, "w", encoding="utf-8") as quota_file:
        json.dump(
            {"date": date.today().isoformat(), "count": get_today_image_count() + 1},
            quota_file,
            ensure_ascii=False,
        )


def format_translation_result(result: dict, language: str = "中文") -> str:
    """将翻译结果转换为网页 Markdown。"""
    translation = result.get("translation", {})
    literal = translation.get("literal", translation.get("Literal", "暂无结果"))
    interpretive = translation.get(
        "interpretive", translation.get("Interpretive", "暂无结果")
    )
    cultural = translation.get(
        "cultural_note",
        translation.get("Cultural Note", translation.get("cultural", "暂无结果")),
    )
    video_prompt = result.get("video_prompt", "暂无结果")
    headings = (
        ("📖 Literal Translation", "🎨 Interpretive Translation", "🌏 Cultural Note", "🎬 Video Prompt")
        if language == "English"
        else ("📖 字面直译", "🎨 意境意译", "🌏 文化解码", "🎬 视频提示词")
    )
    return "\n\n".join(
        [
            f"## {headings[0]}\n{literal}",
            f"## {headings[1]}\n{interpretive}",
            f"## {headings[2]}\n{cultural}",
            f"## {headings[3]}\n{video_prompt}",
        ]
    )


def translate_poem_for_display(poem: str, language: str = "中文") -> str:
    if not poem or not poem.strip():
        return "Please enter a classical Chinese poem first." if language == "English" else "请输入古诗后再进行翻译。"
    try:
        return format_translation_result(process_request(poem.strip()), language)
    except Exception as error:
        return f"Processing failed: {error}" if language == "English" else f"处理失败：{error}"


def generate_image(poem: str):
    if not OPENAI_IMAGE_API_KEY:
        yield "请先配置 APINebula 生图 API Key", None
        return
    if not poem or not poem.strip():
        yield "请先输入古诗，再生成图片。", None
        return
    if get_today_image_count() >= DAILY_IMAGE_LIMIT:
        yield "对不起，今日免费生图额度已经超出", None
        return

    yield "⏳ AI 图片生成中（约 5-10 秒）...", None
    try:
        print(
            "[Image generation] "
            f"base_url={APINEBULA_BASE_URL}, model={APINEBULA_IMAGE_MODEL}, quality={APINEBULA_IMAGE_QUALITY}, "
            f"api_key_configured={bool(OPENAI_IMAGE_API_KEY)}"
        )
        client = openai.OpenAI(
            api_key=OPENAI_IMAGE_API_KEY,
            base_url=APINEBULA_BASE_URL,
        )
        video_prompt = process_request(poem.strip()).get("video_prompt", "")
        if not video_prompt:
            yield "生成失败：未获取到视频提示词。", None
            return
        chinese_art_direction = (
            "Create an original Chinese classical painting inspired image: "
            "elegant ink-wash and gongbi details, Song-dynasty landscape composition, "
            "xuan-paper texture, restrained mineral pigments, misty mountains, "
            "moonlight, subtle vermilion seal accent, poetic negative space, no text, no watermark. "
        )
        image_prompt = chinese_art_direction + video_prompt
        response = client.images.generate(
            model=APINEBULA_IMAGE_MODEL,
            prompt=image_prompt,
            size="1024x1024",
            quality=APINEBULA_IMAGE_QUALITY,
            n=1,
        )
        image_data = response.data[0]
        if getattr(image_data, "b64_json", None):
            image = Image.open(io.BytesIO(base64.b64decode(image_data.b64_json)))
            record_image_generation()
            yield f"✅ 中国风图片生成成功！提示词：{video_prompt}", image
        elif getattr(image_data, "url", None):
            record_image_generation()
            yield f"✅ 中国风图片生成成功！提示词：{video_prompt}", image_data.url
        else:
            yield "生成失败：服务未返回图片数据。", None
    except openai.AuthenticationError as error:
        print(f"[Image generation error] AuthenticationError: {error}")
        yield "生成失败：APINebula API Key 无效或未授权。", None
    except openai.PermissionDeniedError as error:
        print(f"[Image generation error] PermissionDeniedError: {error}")
        yield "生成失败：当前 APINebula 账户没有该图像模型的使用权限。", None
    except openai.RateLimitError as error:
        print(f"[Image generation error] RateLimitError: {error}")
        yield "生成失败：APINebula 账户额度不足或请求过于频繁。", None
    except openai.APIConnectionError as error:
        print(f"[Image generation error] APIConnectionError: {error}")
        yield "生成失败：无法连接 APINebula 服务，请检查网络连接。", None
    except Exception as error:
        # 显示服务端实际失败信息，帮助确认模型名/额度/权限；不输出 Key。
        detail = str(error).replace(OPENAI_IMAGE_API_KEY or "", "[REDACTED]")
        status_code = getattr(getattr(error, "response", None), "status_code", None)
        print(
            "[Image generation error] "
            f"type={type(error).__name__}, status={status_code}, detail={detail}"
        )
        message = f"生成失败（{type(error).__name__}）"
        if status_code:
            message += f"，HTTP {status_code}"
        if detail:
            message += f"：{detail}"
        yield message, None


def correct_audio_for_display(audio_file, target_text: str) -> str:
    if audio_file is None:
        return "请使用麦克风录音后再提交。"
    if not target_text or not target_text.strip():
        return "请输入对应的中文句子。"
    try:
        result = process_audio_request(audio_file, target_text.strip())
        if "error" in result:
            return f"处理失败：{result['error']}"
        errors = result.get("errors", [])
        error_text = (
            "\n".join(
                f"- **{item.get('char', '')}**：识别为 `{item.get('wrong', '')}`，应为 `{item.get('correct', '')}`"
                for item in errors
            )
            if errors
            else "未发现明显发音错误。"
        )
        feedback = result.get("feedback", "请继续练习。")
        if errors and errors[0].get("char") != "长度":
            first_error = errors[0]
            feedback = f"你读错了“{first_error.get('char')}”字，应该读 {first_error.get('correct')}。{feedback}"
        return "\n\n".join(
            [
                f"### 识别出的文字\n{result.get('user_spoken_text', '')}",
                f"### 错误列表\n{error_text}",
                f"### 友好反馈\n{feedback}",
            ]
        )
    except Exception as error:
        return f"处理失败：{error}"


def generate_author_introduction(poem: str) -> str:
    """根据用户输入识别原诗与作者，并生成英文介绍。"""
    if not poem or not poem.strip():
        return "Please enter a poem in the Translation tab first."

    system_prompt = """
You are a careful scholar of Chinese classical poetry. Identify the source and author of
the user's quoted poem only when you can do so confidently. Write an English introduction
of about 300 words with these headings: 'Original Poem', 'Author', and 'Reading the Poem'.
Include the original Chinese text supplied by the user, identify the author and dynasty if
known, and explain the poem's images and cultural context. If the wording is incomplete,
modern, anonymous, or cannot be identified confidently, state that clearly under 'Author'
and discuss only what can be responsibly inferred. Never invent an author, dynasty, title,
or quotation.
""".strip()

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": poem.strip()},
            ],
        )
        return response.choices[0].message.content or "No introduction was returned."
    except Exception as error:
        return f"Unable to identify the author at this time: {error}"


def switch_language(language: str):
    if language == "English":
        return (
            gr.update(value="# Classical Chinese Poetry Translator\nEnter a poem to receive layered translations, a video prompt, images, and pronunciation feedback."),
            gr.update(label="Classical Chinese poem", placeholder="Example: Raising my head, I gaze at the bright moon; lowering it, I think of home."),
            gr.update(value="Translate"), gr.update(value="---\n## AI Image Generation"),
            gr.update(value="Generate Image"),
            gr.update(value="Click the microphone and read the Chinese sentence below. The system will correct your pronunciation automatically."),
            gr.update(label="Target Chinese sentence"), gr.update(label="🎤 Click to record"),
            gr.update(label="Translation"), gr.update(label="Pronunciation Correction"),
        )
    return (
        gr.update(value="# 古诗英语翻译器\n输入古诗，获取三层英译、视频提示词、图片与发音纠正。"),
        gr.update(label="古诗输入", placeholder="例如：举头望明月，低头思故乡。"),
        gr.update(value="开始翻译"), gr.update(value="---\n## AI 图片生成"),
        gr.update(value="生成图片"),
        gr.update(value="点击麦克风按钮，朗读下面的中文句子，系统会自动纠正你的发音。"),
        gr.update(label="对应中文句子"), gr.update(label="🎤 点击麦克风朗读"),
        gr.update(label="古文翻译"), gr.update(label="发音纠正"),
    )


with gr.Blocks(
    title="古诗英语翻译器",
    css=METEOR_CSS,
    js=METEOR_JS,
) as demo:
    language_selector = gr.Radio(choices=["中文", "English"], value="中文", label="Language / 语言")
    app_title = gr.Markdown("# 古诗英语翻译器\n输入古诗，获取三层英译、视频提示词、图片与发音纠正。")

    with gr.Tab("古文翻译") as translation_tab:
        poem_input = gr.Textbox(label="古诗输入", placeholder="例如：举头望明月，低头思故乡。", lines=4)
        translate_button = gr.Button("开始翻译", variant="primary")
        translation_output = gr.Markdown(label="翻译结果")
        translate_button.click(translate_poem_for_display, [poem_input, language_selector], translation_output)

        image_heading = gr.Markdown("---\n## AI 图片生成")
        generate_image_button = gr.Button("生成图片", variant="primary")
        image_status = gr.Markdown(label="生成状态")
        image_display = gr.Image(label="AI 生成图片", type="pil")
        generate_image_button.click(generate_image, poem_input, [image_status, image_display])

    with gr.Tab("发音纠正") as pronunciation_tab:
        pronunciation_help = gr.Markdown("点击麦克风按钮，朗读下面的中文句子，系统会自动纠正你的发音。")
        target_text_input = gr.Textbox(label="对应中文句子", lines=2)
        microphone_input = gr.Audio(
            sources=["microphone"],
            type="filepath",
            label="🎤 点击麦克风朗读",
            elem_id="pronunciation-microphone",
        )
        audio_output = gr.Markdown(label="纠错反馈")
        microphone_input.change(correct_audio_for_display, [microphone_input, target_text_input], audio_output)

    with gr.Tab("Author & Original Poem"):
        gr.Markdown(
            "## Author & Original Poem\n"
            "Enter a poem in the Translation tab, then select this button to receive a careful English introduction of its author, source, and imagery."
        )
        author_intro_button = gr.Button("Identify Author and Explain Poem", variant="secondary")
        author_intro_output = gr.Markdown(label="Author and Poem Introduction")
        author_intro_button.click(
            generate_author_introduction,
            inputs=poem_input,
            outputs=author_intro_output,
        )

    language_selector.change(
        switch_language, language_selector,
        [app_title, poem_input, translate_button, image_heading, generate_image_button,
         pronunciation_help, target_text_input,
         microphone_input, translation_tab, pronunciation_tab],
    )


if __name__ == "__main__":
    demo.launch(allowed_paths=[os.path.join(PROJECT_ROOT, "assets")])
