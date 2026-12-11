from .env import env

EMBEDDING_MODEL = env.str("EMBEDDING_MODEL", "intfloat/multilingual-e5-base")
RERANKER_MODEL = env.str("RERANKER_MODEL", "BAAI/bge-reranker-v2-m3")
# "mps" (Mac GPU) gunicorn jarayonida osilib qoladi, shuning uchun avtomatik tanlanmaydi
DEVICE = env.str("DEVICE", "cpu")
RERANKER_ENABLED = env.bool("RERANKER_ENABLED", True)
OCR_ENABLED = env.bool("OCR_ENABLED", True)
MAX_UPLOAD_MB = env.int("MAX_UPLOAD_MB", 50)

# Bo'laklash (so'zlarda)
CHUNK_WORDS = env.int("CHUNK_WORDS", 160)
CHUNK_OVERLAP = env.int("CHUNK_OVERLAP", 35)
CHUNK_MIN_WORDS = 30

# Qidiruv
RETRIEVE_TOP_K = 50
RERANK_TOP_K = env.int("RERANK_TOP_K", 20)  # 30 bilan sifat bir xil, tezlik 1.5 barobar past (README)
RERANK_MAX_TOKENS = env.int("RERANK_MAX_TOKENS", 512)
RESULTS_TOP_K = 10
RRF_K = 60
MAX_QUERY_LENGTH = 500
