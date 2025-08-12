import logging
from logging.config import fileConfig
import os
import sys
from dotenv import load_dotenv

from alembic import context

# --- Application Context Setup ---
# Bu blok, Alembic'in Flask uygulama bağlamı dışında çalışmasını sağlar.

# Proje kök dizinini path'e ekle
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)
load_dotenv(os.path.join(project_root, '.env'))

# Gerekli modülleri import et
from app import create_app
from app.extensions import db

# Flask uygulamasını oluştur
app = create_app(os.getenv('FLASK_CONFIG') or 'dev')

# --- Alembic Configuration ---

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)
logger = logging.getLogger('alembic.env')

# Uygulama bağlamı içinde çalışacak şekilde tüm mantığı sarmala
with app.app_context():
    # add your model's MetaData object here
    # for 'autogenerate' support
    target_metadata = db.metadata

    def run_migrations_offline() -> None:
        """Run migrations in 'offline' mode."""
        url = config.get_main_option("sqlalchemy.url")
        context.configure(
            url=url,
            target_metadata=target_metadata,
            literal_binds=True,
            dialect_opts={"paramstyle": "named"},
        )

        with context.begin_transaction():
            context.run_migrations()

    def run_migrations_online() -> None:
        """Run migrations in 'online' mode."""
        connectable = db.get_engine()

        with connectable.connect() as connection:
            context.configure(
                connection=connection, target_metadata=target_metadata
            )

            with context.begin_transaction():
                context.run_migrations()

    if context.is_offline_mode():
        run_migrations_offline()
    else:
        run_migrations_online()