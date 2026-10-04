

import os
from pathlib import Path
from django.core.asgi import get_asgi_application
from decouple import Config, RepositoryEnv


env_file = Path(__file__).resolve().parent / '.env'
config = Config(RepositoryEnv(str(env_file)))
env_id = config('BLOG_ENV_ID', default='local')

os.environ.setdefault('DJANGO_SETTINGS_MODULE', f'settings.env.{env_id}')


application = get_asgi_application()
