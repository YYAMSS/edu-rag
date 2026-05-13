from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "mysql+aiomysql://edu_user:EduPass2024!@localhost:3306/edu_rag"

    # Milvus
    MILVUS_HOST: str = "localhost"
    MILVUS_PORT: int = 19530

    # MinIO
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET_RAW: str = "edu-rag-raw"
    MINIO_BUCKET_CONVERTED: str = "edu-rag-converted"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Neo4j
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "Neo4jPass2024!"

    # BGE-M3
    BGE_M3_MODEL_PATH: str = "BAAI/bge-m3"

    # MinerU / Office2MD
    MINERU_ENDPOINT: str = "http://localhost:8080"
    OFFICE2MD_ENDPOINT: str = "http://localhost:8080"

    # Auth service URL (for cross-service JWT verification)
    AUTH_SERVICE_URL: str = "http://localhost:8002"

    # Dev mode
    DEV_BYPASS_AUTH: bool = True

    # LLM
    LLM_API_KEY: str = "sk-2ed62896ac234f5493b37c156025ce16"
    LLM_BASE_URL: str = "https://api.deepseek.com"
    LLM_MODEL: str = "deepseek-v4-pro"

    # File limits
    MAX_FILE_SIZE: int = 50 * 1024 * 1024  # 50MB
    MAX_FILE_COUNT: int = 20

    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
