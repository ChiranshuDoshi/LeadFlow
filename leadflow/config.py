import os

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://leadflow:leadflow_dev@localhost:5433/leadflow"
)
