
from sqlalchemy import create_engine, text
from app.core.config import settings

if not settings.TEST_DATABASE_URL:
    raise RuntimeError("TEST_DATABASE_URL is not configured")

test_engine = create_engine(
    settings.TEST_DATABASE_URL,
    pool_pre_ping=True
)

try:
    with test_engine.connect() as connection:
        result = connection.execute(text("SELECT 1"))

        print("Test database connected successfully!")
        print("Query result:", result.scalar())

except Exception as e:
    print("Test database connection failed!")
    print(e)

finally:
    test_engine.dispose()
