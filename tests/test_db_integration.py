import os
import pytest
import asyncio
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

@pytest.mark.skipif(os.getenv('DATABASE_URL') is None, reason='No DATABASE_URL provided')
async def test_transactions_endpoint_runs_and_inserts():
    from green_palma import db
    from main import app as tested_app
    # initialize client and ensure app startup runs
    async with AsyncClient(app=tested_app, base_url='http://test') as ac:
        resp = await ac.get('/health')
        assert resp.status_code == 200
        # create a transaction
        payload = {
            'date': '2025-11-12T00:00:00Z',
            'posted_at': '2025-11-12T00:00:00Z',
            'description': 'pytest tx',
            'lines': [{'account':'4000','debit':100,'credit':0,'description':'t1'}]
        }
        r = await ac.post('/transactions', json=payload)
        assert r.status_code == 200 or r.status_code == 201
