from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Local deployment configuration; secrets come only from the environment."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "postgresql+psycopg://arch:arch_local@localhost:5432/arch"
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "arch_local_password"
    max_repo_bytes: int = Field(100_000_000, gt=0)
    max_files: int = Field(3000, gt=0)
    max_file_bytes: int = Field(500_000, gt=0)
    clone_timeout: int = Field(90, gt=0)
    max_jobs: int = Field(2, ge=1, le=8)
    long_function: int = Field(50, ge=1)
    max_nesting: int = Field(4, ge=1)
    max_fan: int = Field(15, ge=1)
    llm_provider: str = "ollama"
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:1b"
    groq_api_key: str = ""
    groq_model: str = "llama-3.1-8b-instant"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    llm_timeout: float = Field(20, gt=0)


settings = Settings()
