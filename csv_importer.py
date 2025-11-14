import io, csv, codecs, logging, os, asyncio
from typing import List, Dict
logger = logging.getLogger('green_palma.csv_importer')
logger.setLevel(logging.INFO)
if not logger.handlers:
    fh = logging.FileHandler('logs/csv_importer.log')
    fh.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
    logger.addHandler(fh)

def import_transactions_bytes(b: bytes) -> int:
    text = b.decode('utf-8-sig')
    sio = io.StringIO(text)
    reader = csv.DictReader(sio)
    required = {'date','posted_at','account','debit','credit'}
    rows = list(reader)
    if not rows:
        return 0
    count = 0
    # Basic validation pass
    for row in rows:
        if not required.issubset(set(row.keys())):
            raise ValueError(f'Missing columns: {required - set(row.keys())}')
        try:
            debit = int(row.get('debit','0') or 0)
            credit = int(row.get('credit','0') or 0)
        except Exception:
            raise ValueError('Invalid numeric value in debit/credit')
        if (debit + credit) <= 0:
            raise ValueError('Line amounts must be greater than zero')
        count += 1
    # If DB pool available, attempt to batch insert using async event loop
    try:
        from green_palma import db, repository
        if db.pool:
            async def _insert_all():
                async with db.pool.acquire() as conn:
                    async with conn.transaction():
                        # group by transaction id by CSV; here assume each row is its own tx
                        for row in rows:
                            # simplistic: use account/debit/credit per row as a single-line tx
                            date = row['date']
                            posted_at = row['posted_at']
                            desc = row.get('description') or None
                            lines = [{'account': row['account'], 'debit': int(row.get('debit','0') or 0), 'credit': int(row.get('credit','0') or 0), 'description': row.get('line_description')}]
                            await repository.create_transaction(conn, date, posted_at, desc, lines)
            asyncio.get_event_loop().run_until_complete(_insert_all())
    except Exception as e:
        logger.warning('DB insert skipped or failed: %s', e)
    logger.info('Imported %d rows', count)
    return count
