# Источники

Проверены [FreeLLMAPI 08514c9](https://github.com/lov0u/freellmapi/tree/08514c9146288bc50f971bbdd3d4729118e657ec), README, server/src/routes/proxy.ts, services/model-listing.ts. MIT, Node, SQLite. Только локальный запуск для проверки. Внешние тарифы зависят от поставщика. Локально использованы Qwen3 1.7B GGUF, Piper ISSAI, Pillow, NumPy, FFmpeg с libx264. Источники весов в models.sh, суммы в models.sha256. Сведения о голосе, Lemo, Agent Reach, Ponytail, SkillSpector и лицензиях в ROADMAP.md и third_party. Мелодия написана в score.py без чужих записей.

## Дополнительные проекты

Состояние по запросам к GitHub. Изучение ограничено доступными метаданными и README. Эти инструменты не установлены. Цены, требования конкретных весов и допустимость коммерческого применения требуют отдельной проверки. Отсутствие GPU ограничивает запуск тяжёлых видеомоделей. Настольные приложения и внешние агенты не требуются для текущей задачи.

| Репозиторий | SPDX или ответ API |
|---|---|
| [msitarzewski/agency-agents-app](https://github.com/msitarzewski/agency-agents-app) | MIT |
| [gongnyang/awesome-ai-motion](https://github.com/gongnyang/awesome-ai-motion) | NOASSERTION |
| [ColinGPT9/clips-studio](https://github.com/ColinGPT9/clips-studio) | Apache-2.0 |
| [upscayl/upscayl](https://github.com/upscayl/upscayl) | AGPL-3.0 |
| [codeWithNitish01/OpenUltron](https://github.com/codeWithNitish01/OpenUltron) | Apache-2.0 |
| [openclaw/openclaw](https://github.com/openclaw/openclaw) | MIT |
| [n8n-io/n8n](https://github.com/n8n-io/n8n) | NOASSERTION |
| [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify) | Apache-2.0 |
| [gyuv/youtube-ai-agent](https://github.com/gyuv/youtube-ai-agent) | MIT |
| [Zulgo/video-generation-automation](https://github.com/Zulgo/video-generation-automation) | AGPL-3.0 |
| [alimaandev/shortube](https://github.com/alimaandev/shortube) | MIT |
| [ahmdd4vd/MotionCraft](https://github.com/ahmdd4vd/MotionCraft) | MIT |
| [open-webui/desktop](https://github.com/open-webui/desktop) | AGPL-3.0 |
| [Lightricks/LTX-Video](https://github.com/Lightricks/LTX-Video) | Apache-2.0 |
| [Wan-Video/Wan2.1](https://github.com/Wan-Video/Wan2.1) | Apache-2.0 |
| [comfyanonymous/ComfyUI](https://github.com/comfyanonymous/ComfyUI) | GPL-3.0 |
| [SandAI-org/MAGI](https://github.com/SandAI-org/MAGI) | 404 |
| [HumanAIGC/MuseTalk](https://github.com/HumanAIGC/MuseTalk) | 404 |
| [QwenLM/Qwen-Image](https://github.com/QwenLM/Qwen-Image) | Apache-2.0 |
| [Tencent-Hunyuan/HunyuanVideo](https://github.com/Tencent-Hunyuan/HunyuanVideo) | NOASSERTION |
| [TencentARC/IP-Adapter](https://github.com/TencentARC/IP-Adapter) | 404 |
| [openai/whisper](https://github.com/openai/whisper) | MIT |
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | Apache-2.0 |

Локальная опция синхронизации использует официальный механизм include_alignments Piper. Сверены SHA256 загруженных wheels с PyPI и структура архивов. onnx 1.22.0 и ml_dtypes 0.5.4 — Apache-2.0, protobuf 6.33.6 — BSD-3-Clause. Веса ISSAI не изменены на диске. Bubblewrap уже установлен, Linux namespaces, LGPL-2.0-or-later. Проверка лицензий RU Irina и EN Lessac по карточкам rhasspy/piper-voices не дала достаточных оснований для коммерческой интеграции.
