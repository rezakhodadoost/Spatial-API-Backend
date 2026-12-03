import os

from dotenv import load_dotenv


load_dotenv()


class Settings:
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")

    DB_POOL_MIN_SIZE: int = int(
        os.getenv("DB_POOL_MIN_SIZE", "2")
    )

    DB_POOL_MAX_SIZE: int = int(
        os.getenv("DB_POOL_MAX_SIZE", "10")
    )


settings = Settings()