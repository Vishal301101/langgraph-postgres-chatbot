from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row
from langgraph.checkpoint.postgres import PostgresSaver
from app.config import get_secret

_pool = None

def get_pool():
    global _pool
    if _pool is None:
        uri = get_secret("POSTGRES_URI")
        _pool = ConnectionPool(
            conninfo=uri,
            max_size=5,
            kwargs={"autocommit": True},
            check=ConnectionPool.check_connection,
        )
    return _pool

def get_checkpointer():
    checkpointer = PostgresSaver(get_pool())
    checkpointer.setup()
    return checkpointer

def init_threads_table():
    """Our own lightweight table, separate from LangGraph's checkpoint tables."""
    with get_pool().connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS threads (
                thread_id TEXT PRIMARY KEY,
                title TEXT NOT NULL DEFAULT 'New conversation',
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
        """)

def create_thread(thread_id: str):
    with get_pool().connection() as conn:
        conn.execute(
            "INSERT INTO threads (thread_id) VALUES (%s) ON CONFLICT DO NOTHING",
            (thread_id,),
        )

def update_thread_title(thread_id: str, title: str):
    title = title.strip()[:50]
    with get_pool().connection() as conn:
        conn.execute(
            "UPDATE threads SET title = %s WHERE thread_id = %s",
            (title, thread_id),
        )

def list_threads():
    with get_pool().connection() as conn:
        conn.row_factory = dict_row
        rows = conn.execute(
            "SELECT thread_id, title, created_at FROM threads ORDER BY created_at DESC"
        ).fetchall()
    return rows