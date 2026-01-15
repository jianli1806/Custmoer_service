from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # 应用配置
    APP_NAME: str = "Intelligent Customer Service"
    VERSION: str = "1.0.0"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # 数据库配置
    DATABASE_URL: str = "postgresql+asyncpg://postgres:password@localhost:5432/customer_service"
    
    # Redis配置
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_TTL: int = 3600  # 1小时
    
    # 向量数据库配置
    CHROMA_PERSIST_DIR: str = "./chroma_db"
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    
    # Ollama配置
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2:3b"
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"
    
    # AI配置
    USE_OLLAMA: bool = True  # 使用Ollama而不是OpenAI
    OPENAI_API_KEY: Optional[str] = None  # 保留以防万一需要
    OPENAI_MODEL: str = "gpt-3.5-turbo"
    MAX_TOKENS: int = 1000
    TEMPERATURE: float = 0.1
    
    # 性能配置
    MAX_WORKERS: int = 4
    CACHE_SIZE: int = 1000
    REQUEST_TIMEOUT: int = 30
    
    # 监控配置
    LANGSMITH_API_KEY: Optional[str] = None
    LANGSMITH_PROJECT: str = "customer-service-rag"
    METRICS_PORT: int = 9090
    
    # 业务配置
    SIMILARITY_THRESHOLD: float = 0.7
    MAX_RETRIEVAL_DOCS: int = 5
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()