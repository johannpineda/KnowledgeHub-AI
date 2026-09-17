from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://knowledgehub:knowledgehub@localhost:5432/knowledgehub"
    openai_api_key: str = ""
    chat_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536
    chunk_size: int = 1200
    chunk_overlap: int = 200
    top_k: int = 5

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
