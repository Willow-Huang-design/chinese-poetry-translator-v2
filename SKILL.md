---
name: chinese-poetry-translator-v2
description: 中国古典诗词翻译、生图与中文发音纠正 Skill。用于开发、维护或扩展本项目的翻译、提示词、图像生成和语音反馈功能。
---

# Chinese Poetry Translator v2 Skill

这是一个面向中国古典诗词学习与创作的应用 Skill，涵盖三层英译、诗意视觉提示词、国风 AI 生图和中文发音纠正。

## 功能说明

- **三层翻译**：将输入古文解析为字面直译（Literal）、意境意译（Interpretive）与文化解码（Cultural Note）。
- **视觉提示词**：基于直译与意译组合英文提示词，供用户在视频或图像创作工具中使用；项目本身不生成视频。
- **国风生图**：将诗意提示词与水墨、工笔、宣纸、山水等艺术方向结合，通过 OpenAI 兼容图像 API 生成图片。
- **发音纠正**：用 Whisper 转录麦克风音频，利用 `pypinyin` 对目标句和识别文本进行拼音对比，返回错误字与练习建议。
- **作者介绍**：在可可靠识别来源时，以英文介绍输入诗句的作者、时代与意象；不确定时必须明确说明，不能虚构。

## 工作流程

1. 从 `.env` 读取翻译服务和生图服务配置；绝不将真实 API Key 写入代码、文档或日志。
2. 翻译请求由 `scripts/main.py` 的 `process_request()` 处理，输出三层翻译与视觉提示词。
3. 网页层 `web_app.py` 呈现翻译结果，并把提示词传入生图流程；成功的生图会计入每日免费额度。
4. 发音请求由 `process_audio_request()` 调用 Whisper 和拼音比对逻辑，返回识别文本、错误列表与友好反馈。
5. 任何 API 错误都应提供不泄露密钥的用户友好提示，并将详细错误仅用于本地排查。

## 依赖

- Python 3、Gradio、OpenAI Python SDK、python-dotenv
- OpenAI Whisper、pypinyin、Pillow、Rich
- FFmpeg（Whisper 音频解码所需）
- 可用的 DeepSeek/OpenAI 兼容 API 凭据，配置在 `.env`

## 相关文件

- `scripts/main.py`：翻译、提示词与发音纠正逻辑。
- `web_app.py`：网页界面、图像生成、每日额度与动态背景。
- `.env.example`：安全的环境变量模板。
- `requirements.txt`：可安装的 Python 依赖列表。
