from alembic import context

from app.config import get_settings
from app.db import make_engine
from app.models import Base

url = context.config.attributes.get("url") or get_settings().db_url
engine = make_engine(url)
with engine.connect() as conn:
    context.configure(connection=conn, target_metadata=Base.metadata, render_as_batch=conn.dialect.name == "sqlite")
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()