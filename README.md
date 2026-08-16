# Chinese Poetry Translator v2

一个融合中国古典诗词翻译、国风 AI 生图与中文发音纠正的 Gradio 网页应用。输入古诗或古文后，应用会给出多层英文翻译、文化背景解读和可用于视觉创作的提示词。

## 功能

- 三层古文英译：字面直译、意境意译、文化解码。
- 自动生成与诗意相符的视频/视觉创作提示词（仅生成提示词，不生成视频）。
- 国风 AI 生图：通过 OpenAI 兼容图像 API 生成水墨与工笔风格图片，并限制每日 5 张免费额度。
- 发音纠正：使用麦克风录音、Whisper 转录与拼音逐字比对，给出友好纠错建议。
- 作者与原诗介绍：根据输入诗句，以英文说明作者、出处和意象；无法可靠识别时不会编造信息。
- 中英文界面切换与国风动态流星背景。

## 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/<your-username>/chinese-poetry-translator-v2.git
cd chinese-poetry-translator-v2
```

### 2. 配置环境变量

复制示例文件并填写你自己的 API Key：

```bash
copy .env.example .env
```

macOS / Linux：

```bash
cp .env.example .env
```

在 `.env` 中配置 DeepSeek 翻译服务与 OpenAI 兼容图像服务：

```env
# 翻译用 DeepSeek API（通过中转）
OPENAI_API_KEY=your-deepseek-api-key
OPENAI_BASE_URL=https://api.deepseek.com
MODEL_NAME=deepseek-chat

# 生图用 OpenAI 兼容 API（如 APINebula）
OPENAI_IMAGE_API_KEY=your-image-api-key
```

如使用 APINebula，可按需要额外设置 `APINEBULA_IMAGE_MODEL`（默认 `gpt-image-2`）和 `APINEBULA_IMAGE_QUALITY`（默认 `medium`）。

### 3. 安装依赖

建议先创建虚拟环境：

```bash
python -m venv venv
```

Windows PowerShell：

```powershell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

macOS / Linux：

```bash
source venv/bin/activate
pip install -r requirements.txt
```

发音识别依赖 FFmpeg，请先在系统中安装 FFmpeg 并确保其可在命令行运行。Whisper 的 `base` 模型会在首次发音纠正时自动下载。

### 4. 运行

```bash
python web_app.py
```

在终端显示的本地地址（通常为 `http://127.0.0.1:7860`）打开网页即可使用。

## 技术栈

- Python 3
- Gradio
- OpenAI Python SDK（兼容 DeepSeek 与图像 API）
- OpenAI Whisper
- pypinyin
- Pillow
- Three.js（网页动态流星背景）

## 项目结构

```text
.
├── scripts/main.py       # 翻译、提示词与发音纠正核心逻辑
├── web_app.py            # Gradio 网页界面与生图功能
├── assets/               # 国风背景及运行时资源
├── .env.example          # 环境变量示例（不含真实密钥）
└── requirements.txt      # Python 依赖
```

## 许可证

本项目采用 [MIT License](LICENSE)。如尚未添加 `LICENSE` 文件，请在发布前加入标准 MIT 许可证文本。
