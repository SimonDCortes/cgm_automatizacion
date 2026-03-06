from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "CGM Automatizacion - Backend"
    DATABASE_URL: str = "sqlite:///./cgm_data.db"
    
    # Mocks initial settings
    QUOIA_API_URL: str = "http://mock.quoia/api"
    FUSION_API_URL: str = "http://mock.fusion/api"
    
    class Config:
        env_file = ".env"

settings = Settings()
