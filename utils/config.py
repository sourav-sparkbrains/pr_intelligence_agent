from pydantic_settings import BaseSettings

class Settings(BaseSettings):

    #github
    GITHUB_WEBHOOK_SECRET: str
    GITHUB_TOKEN: str

    #jira
    JIRA_API_TOKEN: str
    JIRA_BASE_URL: str
    JIRA_EMAIL: str

    #mongo
    MONGO_URI: str
    MONGO_DB_NAME: str = "PR"
    MONGO_COLLECTION_PR: str = "pr_reviews"

    #Qdrant
    QDRANT_HOST: str ="localhost"
    QDRANT_PORT: int = 6333
    QDRANT_COLLECTION_NAME: str = "pr_reviews"

    #model
    llm: str = "Qwen/Qwen2.5-Coder-1.5B-Instruct"

    #app
    app_name: str = "PrIntelligenceSystem"
    app_env: str = "development"

    #GROQ
    GROQ_API_KEY: str

    class Config:
        env_file = ".env"


settings = Settings()