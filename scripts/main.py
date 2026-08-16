import os
import json

import openai
import pypinyin
import whisper
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table


load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL")
MODEL_NAME = os.getenv("MODEL_NAME")

client = openai.OpenAI(
    api_key=OPENAI_API_KEY,
    base_url=OPENAI_BASE_URL,
)


def translate_poem(text: str) -> dict:
    """将古文翻译为字面直译、意境意译和文化解码。"""
    system_prompt = (
        "你是一位精通中国古典文学与英语修辞的翻译大师。"
        "请对用户输入的古文执行'三层解码'："
        "1. 字面直译（Literal）"
        "2. 意境意译（Interpretive）"
        "3. 文化解码（Cultural Note）。"
        "以 JSON 格式返回。"
    )

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text},
            ],
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content
        return json.loads(content)
    except (openai.OpenAIError, json.JSONDecodeError, IndexError, TypeError) as error:
        return {"error": str(error)}


def generate_video_prompt(literal: str, interpretive: str) -> str:
    """根据直译和意译内容生成视频提示词。"""
    return f"{interpretive} atmosphere, cinematic shot of {literal}, dramatic lighting, 8k."


def correct_pronunciation(audio_file_path: str, target_text: str) -> dict:
    """分析音频中的中文发音，并返回逐字纠错建议。"""
    if not os.path.isfile(audio_file_path):
        return {"error": f"音频文件不存在：{audio_file_path}"}

    try:
        # Whisper 在本地缓存模型；首次调用时会自动下载 base 模型。
        model = whisper.load_model("base")
        transcription = model.transcribe(audio_file_path, language="zh")
        user_spoken_text = transcription.get("text", "").strip()

        target_chars = [char for char in target_text if not char.isspace()]
        spoken_chars = [char for char in user_spoken_text if not char.isspace()]
        target_pinyin = pypinyin.lazy_pinyin(target_text, style=pypinyin.TONE)
        user_pinyin = pypinyin.lazy_pinyin(user_spoken_text, style=pypinyin.TONE)

        errors = []
        for index, (target_char, correct, wrong) in enumerate(
            zip(target_chars, target_pinyin, user_pinyin)
        ):
            if correct != wrong:
                errors.append(
                    {
                        "char": target_char,
                        "wrong": wrong,
                        "correct": correct,
                    }
                )

        if len(spoken_chars) != len(target_chars):
            errors.append(
                {
                    "char": "长度",
                    "wrong": str(len(spoken_chars)),
                    "correct": str(len(target_chars)),
                }
            )

        feedback = (
            "发音非常准确，继续保持！"
            if not errors
            else f"发现 {len(errors)} 处需要改进，请重点练习错误列表中的字词。"
        )
        return {
            "target_text": target_text,
            "user_spoken_text": user_spoken_text,
            "target_pinyin": target_pinyin,
            "user_pinyin": user_pinyin,
            "errors": errors,
            "feedback": feedback,
        }
    except Exception as error:
        return {"error": str(error)}


def process_request(user_input: str) -> dict:
    """执行古文翻译和视频提示词生成。"""
    translation = translate_poem(user_input)
    literal = translation.get("literal", translation.get("Literal", ""))
    interpretive = translation.get("interpretive", translation.get("Interpretive", ""))
    return {
        "translation": translation,
        "video_prompt": generate_video_prompt(literal, interpretive),
    }


def process_audio_request(audio_path: str, target_text: str) -> dict:
    """处理音频发音纠正请求。"""
    return correct_pronunciation(audio_path, target_text)


if __name__ == "__main__":
    poem = "举头望明月，低头思故乡。"
    result = process_request(poem)

    console = Console()
    table = Table(title="古文翻译测试")
    table.add_column("项目", style="cyan")
    table.add_column("结果", style="green")
    table.add_row("Translation", json.dumps(result["translation"], ensure_ascii=False, indent=2))
    table.add_row("Video Prompt", result["video_prompt"])
    console.print(table)

    # 音频测试（需要准备本地音频文件后再启用）
    # audio_result = process_audio_request("path/to/audio.wav", poem)
    # console.print(audio_result)
