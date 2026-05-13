from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # MySQL (read-only from import service)
    DATABASE_URL: str = "mysql+aiomysql://edu_user:EduPass2024!@localhost:3306/edu_rag"

    # Milvus
    MILVUS_HOST: str = "localhost"
    MILVUS_PORT: int = 19530

    # MongoDB (chat history)
    MONGO_URL: str = "mongodb://mongo_admin:MongoPass2024!@localhost:27017/edu_rag_chat?authSource=admin"

    # Neo4j
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "Neo4jPass2024!"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # BGE Models
    BGE_M3_MODEL_PATH: str = "BAAI/bge-m3"
    RERANKER_MODEL_PATH: str = "BAAI/bge-reranker-large"

    # LLM — DeepSeek
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.deepseek.com"
    LLM_MODEL: str = "deepseek-v4-pro"
    LLM_TEMPERATURE: float = 0.3
    LLM_MAX_TOKENS: int = 4096
    LLM_TIMEOUT: int = 120

    # Auth
    DEV_BYPASS_AUTH: bool = True

    # Retrieval defaults
    HYBRID_SEARCH_TOP_K: int = 20
    RRF_K: int = 60
    RRF_TOP_N: int = 20
    RERANK_TOP_K: int = 5
    RERANK_THRESHOLD: float = 0.5

    # History TTL
    HISTORY_TTL_HOURS: int = 24

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
