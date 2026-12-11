"""Modellarni Hugging Face keshiga yuklash.

Django'ga bog'liq emas: Docker build paytida kod ko'chirilishidan oldin, alohida qatlamda ishga tushadi.
Shu sabab kod o'zgarganda bir necha GB lik modellar qayta yuklanmaydi.
"""

import os

from huggingface_hub import snapshot_download

# onnx, openvino va pytorch_model.bin nusxalari kerak emas
_ALLOW = ["*.json", "*.safetensors", "*.model", "*.txt"]
_IGNORE = ["onnx/*", "openvino/*"]


def download(*models: str) -> None:
    for model in models:
        print(f"{model}: {snapshot_download(model, allow_patterns=_ALLOW, ignore_patterns=_IGNORE)}", flush=True)


if __name__ == "__main__":
    download(os.environ["EMBEDDING_MODEL"], os.environ["RERANKER_MODEL"])
