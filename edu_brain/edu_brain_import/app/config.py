from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "mysql+aiomysql://edu_user:edu_pass@localhost:3306/edu_rag"

    # Milvus
    MILVUS_HOST: str = "localhost"
    MILVUS_PORT: int = 19530

    # MinIO
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Neo4j
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "password"

    # BGE-M3
    BGE_M3_MODEL_PATH: str = "BAAI/bge-m3"

    # MinerU
    MINERU_ENDPOINT: str = "http://localhost:8080"

    # Office2MD
    OFFICE2MD_ENDPOINT: str = "http://localhost:8080"

    # Auth service
    AUTH_SERVICE_URL: str = "http://localhost:8003"

    # Dev mode — bypass external auth
    DEV_BYPASS_AUTH: bool = False

    # LLM
    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.openai.com/v1"

    # File limits
    MAX_FILE_SIZE: int = 50 * 1024 * 1024  # 50MB
    MAX_FILE_COUNT: int = 20

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
