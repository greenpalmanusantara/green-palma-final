import os, logging
from datetime import datetime
from fastapi import FastAPI, Request, HTTPException, UploadFile, File, Header
from pydantic import BaseModel, Field, ValidationError
from starlette.responses import JSONResponse, PlainTextResponse
from dotenv import load_dotenv
import asyncio

load_dotenv()

from green_palma import db
from green_palma import repository

DATABASE_URL = os.getenv('DATABASE_URL')

app = FastAPI(title='Green Palma API - final')

logger = logging.getLogger('green_palma.app')
logger.setLevel(logging.INFO)
if not logger.handlers:
    fh = logging.FileHandler('logs/app.log')
    fh.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
    logger.addHandler(fh)

class TransactionLine(BaseModel):
    account: str = Field(..., min_length=1)
    debit: int = Field(ge=0)
    credit: int = Field(ge=0)
    description: str | None = None

class TransactionIn(BaseModel):
    date: datetime
    lines: list[TransactionLine]
    posted_at: datetime
    description: str | None = None

@app.on_event('startup')
async def startup_event():
    if not DATABASE_URL:
        logger.warning('No DATABASE_URL set; DB features disabled')
        return
    await db.init_db_pool(DATABASE_URL)
    logger.info('DB pool initialized')

@app.on_event('shutdown')
async def shutdown_event():
    await db.close_db_pool()
    logger.info('DB pool closed')

@app.get('/health')
async def health():
    return {'status':'ok','time': datetime.utcnow().isoformat()}

@app.post('/transactions')
async def create_transaction(tx: TransactionIn):
    if not db.pool:
        raise HTTPException(status_code=503, detail='Database not configured')
    # validate lines
    for ln in tx.lines:
        if (ln.debit + ln.credit) <= 0:
            raise HTTPException(status_code=400, detail='Line amounts must be greater than zero')
    # prepare lines as dicts
    lines = [ln.dict() for ln in tx.lines]
    tx_id = await repository.create_transaction_with_pool(db.pool, tx.date, tx.posted_at, tx.description, lines)
    return JSONResponse({'status':'created','id': tx_id})

@app.post('/import/csv')
async def import_csv(file: UploadFile = File(...)):
    contents = await file.read()
    # delegate to csv_importer; it will use repository if DB configured
    from csv_importer import import_transactions_bytes
    count = import_transactions_bytes(contents)
    return JSONResponse({'imported': count})
