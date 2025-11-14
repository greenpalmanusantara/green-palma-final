from typing import List, Dict, Any
from .db import pool
import asyncpg

async def create_transaction(conn: asyncpg.Connection, date, posted_at, description, lines: List[Dict[str,Any]]):
    # Insert transaction and lines in a tx
    row = await conn.fetchrow('''
        INSERT INTO transactions (date, posted_at, description)
        VALUES ($1, $2, $3) RETURNING id
    ''', date, posted_at, description)
    tx_id = row['id']
    # Insert lines
    for ln in lines:
        await conn.execute('''
            INSERT INTO transaction_lines (transaction_id, account, debit, credit, description)
            VALUES ($1, $2, $3, $4, $5)
        ''', tx_id, ln['account'], ln.get('debit',0), ln.get('credit',0), ln.get('description'))
    return tx_id

async def create_transaction_with_pool(pool, date, posted_at, description, lines):
    async with pool.acquire() as conn:
        async with conn.transaction():
            return await create_transaction(conn, date, posted_at, description, lines)
