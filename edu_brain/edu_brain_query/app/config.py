from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # MySQL (read-only)
    DATABASE_URL: str = "mysql+aiomysql://edu_user:edu_pass@localhost:3306/edu_rag"

    # Milvus
    MILVUS_HOST: str = "localhost"
    MILVUS_PORT: int = 19530

    # MongoDB
    MONGO_URL: str = "mongodb://localhost:27017/edu_rag_chat"

    # Neo4j
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "password"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # BGE Models
    BGE_M3_MODEL_PATH: str = "BAAI/bge-m3"
    RERANKER_MODEL_PATH: str = "BAAI/bge-reranker-large"

    # LLM — Anthropic-compatible API (DeepSeek)
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.deepseek.com/anthropic"

    # Auth Service
    AUTH_SERVICE_URL: str = "http://localhost:8000"

    # Dev mode — bypass external auth
    DEV_BYPASS_AUTH: bool = False

    # Retrieval defaults
    HYBRID_SEARCH_TOP_K: int = 20
    RRF_K: int = 60
    RRF_TOP_N: int = 20
    RERANK_TOP_K: int = 5
    RERANK_THRESHOLD: float = 0.5

    # LLM defaults
    LLM_MODEL: str = "deepseek-v4-pro"
    LLM_TEMPERATURE: float = 0.3
    LLM_MAX_TOKENS: int = 4096
    LLM_TIMEOUT: int = 120

    # History TTL (hours)
    HISTORY_TTL_HOURS: int = 24

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
    }


settings = Settings()
