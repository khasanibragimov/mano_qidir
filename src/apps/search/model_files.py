"""Modellarni Hugging Face keshiga yuklash va keshdagi manzilini topish.

Django'ga bog'liq emas: Docker build paytida kod ko'chirilishidan oldin, alohida qatlamda ishga tushadi.
Shu sabab kod o'zgarganda modellar qayta yuklanmaydi.
"""

import os

from huggingface_hub import snapshot_download

RERANKER_WEIGHTS = "onnx/model_int8.onnx"

# Repo'larda bir modelning ko'p nusxasi bor (onnx, openvino, pytorch...), faqat keraklisi olinadi
_ALLOW = ["*.json", "*.safetensors", "*.model", "*.txt", RERANKER_WEIGHTS]


def local_path(model: str) -> str:
    """Modelning lokal papkasi. Yuklanmagan bo'lsa, yuklab oladi."""
    return snapshot_download(model, allow_patterns=_ALLOW, ignore_patterns=["openvino/*", "onnx/*.json"])


if __name__ == "__main__":
    for name in (os.environ["EMBEDDING_MODEL"], os.environ["RERANKER_MODEL"]):
        print(f"{name}: {local_path(name)}", flush=True)
