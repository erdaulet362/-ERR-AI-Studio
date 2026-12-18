"""Task-specific model selection for the studio's zero-budget local jobs."""

from pathlib import Path
import subprocess
import wave
import io

STUDIO = Path(__file__).resolve().parents[1]
TEXT_MODEL = "qwen2.5-0.5b-instruct-q4_k_m"
SPEECH_MODEL = "piper-kk_KZ-issai-high"
TEXT_TASKS = frozenset({"hook", "meta", "teaser"})
CONTROL_TOKENS = ("<|im_start|>", "<|im_end|>", "[end of text]")


class LocalModelError(RuntimeError):
    """No compatible local model or invalid model output."""


def select_model(task, language):
    if task in TEXT_TASKS and language == "en":
        required = ("tools/offline", "tools/llama/llama-cli", "tools/llama/qwen.gguf")
        model = TEXT_MODEL
    elif task == "speech" and language == "kk":
        required = ("runtime/models/kk_KZ-issai-high.onnx", "runtime/models/kk_KZ-issai-high.onnx.json")
        model = SPEECH_MODEL
    else:
        raise LocalModelError(f"No verified local model for {task}/{language}")
    if any(not (STUDIO / path).is_file() for path in required):
        raise LocalModelError(f"Missing local files for {model}")
    return model


def draft(task, language, prompt):
    """Return the model and generated draft; the caller owns editorial approval."""
    model = select_model(task, language)
    if not 0 < len(prompt.strip()) <= 900 or any(token in prompt for token in CONTROL_TOKENS):
        raise LocalModelError("Expected a brief of 1–900 characters without model delimiters")
    try:
        response = subprocess.run(
            [STUDIO / "tools/draft", prompt],
            cwd=STUDIO, capture_output=True, text=True, encoding="utf-8",
            timeout=40, check=True,
        )
    except (OSError, subprocess.SubprocessError, UnicodeError) as exc:
        raise LocalModelError(f"Local generation failed ({type(exc).__name__})") from exc
    output = response.stdout.partition("[end of text]")[0].strip()
    if not output or len(output) > 800 or any(token in output for token in CONTROL_TOKENS):
        raise LocalModelError("Invalid draft")
    if task == "teaser" and (not output.endswith("?") or output.count("?") != 1 or len(output) > 120 or "\n" in output):
        raise LocalModelError("Teaser must be one short question")
    return model, output


def synthesize(language, text, speaker, speed=1):
    """Use the existing Piper implementation and validate the actual waveform."""
    model = select_model("speech", language)
    from voices import speak
    if not 0 < len(text.strip()) <= 300 or not 0 <= speaker < 6 or not .8 <= speed <= 1.2:
        raise LocalModelError("Unsupported speech parameters")
    payload = speak(text, speaker, speed)
    with wave.open(io.BytesIO(payload)) as pcm:
        frames = pcm.getnframes()
        if pcm.getframerate() != 22050 or pcm.getnchannels() != 1 or frames < 2205:
            raise LocalModelError("Invalid Piper PCM")
        if not any(pcm.readframes(frames)):
            raise LocalModelError("Silent Piper PCM")
    return model, payload
