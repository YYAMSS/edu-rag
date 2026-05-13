def test_settings_defaults():
    from app.config import Settings
    s = Settings(_env_file=None)
    assert s.MILVUS_HOST == "localhost"
    assert s.MILVUS_PORT == 19530
    assert s.MAX_FILE_SIZE == 50 * 1024 * 1024
    assert s.MAX_FILE_COUNT == 20
    assert s.DEV_BYPASS_AUTH is True
    assert s.LLM_BASE_URL == "https://api.deepseek.com"
    assert s.LLM_MODEL == "deepseek-v4-pro"


def test_mysql_database_url():
    from app.config import Settings
    s = Settings(_env_file=None)
    assert "mysql+aiomysql" in s.DATABASE_URL
    assert "edu_rag" in s.DATABASE_URL
