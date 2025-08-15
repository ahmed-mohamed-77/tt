from pydantic_settings import BaseSettings, SettingsConfigDict

class Setting(BaseSettings):
    sqlalchemy_database_uri: str
    postgres_db: str
    postgres_user: str
    postgres_password: str
    postgres_host: str
    postgres_port: str
    
    # for the chatbot Tracking
    langsmith_tracing: bool
    langsmith_api_key: str
    langsmith_project: str
    
    # uvicorn config
    api_host: str
    api_port: int
    
    secret_key: str
    algorithm: str
    access_token_token_expire: int
    refresh_token_expire_in_days: int

    
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

setting = Setting()


"""_summary_

SQLALCHEMY_DATABASE_URI=postgresql://postgres:1111@localhost:5432/RoyalVision
POSTGRES_USER=postgres
POSTGRES_PASSWORD=1111
POSTGRES_DB=RoyalVision
POSTGRES_HOST=localhost
POSTGRES_PORT=5432


LANGSMITH_TRACING=true
# LANGSMITH_ENDPOINT="https://api.smith.langchain.com"
LANGSMITH_API_KEY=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
LANGSMITH_PROJECT=TrackOllamaModels

API_HOST=0.0.0.0
API_PORT=8000

SECRET_KEY=578de2c930ed22667f86be09d9fcd90350c3881d2b8b36318af5a7e0e3f9829d
ALGORITHM=HS256
ACCESS_TOKEN_TOKEN_EXPIRE=30
REFRESH_TOKEN_EXPIRE_IN_DAYS=30
"""