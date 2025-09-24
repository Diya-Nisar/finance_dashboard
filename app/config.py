from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    SMTP_HOST: str
    SMTP_PORT: int = 587
    SMTP_USERNAME: str
    SMTP_PASSWORD: str
    ALERT_FROM: str
    ALERT_TO: str
    ALERT_THRESHOLD: int = 80

    class Config:
        env_file = ".env"

print("Config loaded")
settings = Settings()
print(settings.dict())

