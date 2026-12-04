import argparse
import json
import sqlite3
from pathlib import Path


def build(output):
    output = Path(output)
    if output.exists():
        raise FileExistsError('Use a new snapshot filename')
    facts = json.loads((Path(__file__).parent / 'examples/facts.json').read_text(encoding='utf-8'))
    with sqlite3.connect(output) as db:
        db.execute('CREATE TABLE facts(id TEXT PRIMARY KEY, subject TEXT, predicate TEXT, object TEXT, text TEXT, source TEXT)')
        db.executemany('INSERT INTO facts VALUES (:id,:subject,:predicate,:object,:text,:source)', facts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--output', help='Build synthetic demo')
    mode.add_argument('--config', help='Build private PDF snapshot')
    args = parser.parse_args()
    if args.config:
        from pdf_ingestion import build_from_config
        build_from_config(args.config)
    else:
        build(args.output)
