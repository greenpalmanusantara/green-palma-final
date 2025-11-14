import os
import asyncpg
import logging
logger = logging.getLogger('green_palma.db')

pool: asyncpg.pool.Pool | None = None

async def init_db_pool(dsn: str, min_size: int = 1, max_size: int = 10):
    global pool
    if pool is None:
        logger.info("Initializing DB pool")
        pool = await asyncpg.create_pool(dsn, min_size=min_size, max_size=max_size)
    return pool

async def close_db_pool():
    global pool
    if pool is not None:
        await pool.close()
        pool = None

async def fetchrow(query: str, *args):
    if pool is None:
        raise RuntimeError("DB pool not initialized")
    async with pool.acquire() as conn:
        return await conn.fetchrow(query, *args)

async def fetch(query: str, *args):
    if pool is None:
        raise RuntimeError("DB pool not initialized")
    async with pool.acquire() as conn:
        return await conn.fetch(query, *args)

async def execute(query: str, *args):
    if pool is None:
        raise RuntimeError("DB pool not initialized")
    async with pool.acquire() as conn:
        return await conn.execute(query, *args)
