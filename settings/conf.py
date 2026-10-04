from pathlib import Path
from decouple import Config, RepositoryEnv, Csv

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = Path(__file__).resolve().parent / '.env'

config = Config(RepositoryEnv(str(ENV_FILE)))

def as_bool(value: str | bool) -> bool:
    if isinstance(value, bool):
        return value
    return value.strip().lower() in ['true', '1', 'yes', 'on']


SECRET_KEY: str = config('BLOG_SECRET_KEY')
ENV_ID: str = config('BLOG_ENV_ID', default='local')
DEBUG: bool = config('BLOG_DEBUG', default=False)


ALLOWED_HOSTS: list[str] = config(
'BLOG_ALLOWED_HOSTS', default='127.0.0.1, localhost', cast=Csv()
)

REDIS_URL: str = config('BLOG_REDIS_URL', default='redis://localhost:6379/0')

DB_NAME: str = config('BLOG_DB_NAME', default='blog')
DB_USER: str = config('BLOG_DB_USER', default='blog')
DB_PASSWORD: str = config('BLOG_DB_PASSWORD', default='')
DB_HOST: str = config('BLOG_DB_HOST', default='localhost')
DB_PORT: str = config('BLOG_DB_PORT', default=5432)