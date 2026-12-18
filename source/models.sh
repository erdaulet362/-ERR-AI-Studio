#!/bin/sh
set -eu
mkdir -p models
for name in kk_KZ-issai-high.onnx kk_KZ-issai-high.onnx.json; do
 curl -fLSs "https://huggingface.co/rhasspy/piper-voices/resolve/main/kk/kk_KZ/issai/high/$name" -o "models/$name"
done
curl -fLSs https://huggingface.co/bartowski/Qwen_Qwen3-1.7B-GGUF/resolve/main/Qwen_Qwen3-1.7B-Q4_K_M.gguf -o models/qwen.gguf
sha256sum -c models.sha256
