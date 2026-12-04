"""Local PDF ingestion. Never sends documents or paths to an external API."""
import hashlib
import re
import sqlite3
import tempfile
import os
from pathlib import Path
from contextlib import closing
from security import validate, privacy_reason
from semantic_index import index, MODEL

def chunks(text, size=1600, overlap=200):
    text = re.sub(r'\s+', ' ', text).strip()
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            split = text.rfind(' ', start + size // 2, end)
            if split > start:
                end = split
        yield text[start:end]
        if end == len(text):
            break
        start = end - overlap

def build_from_config(config_path):
    import yaml
    from pypdf import PdfReader
    config_path = Path(config_path).resolve()
    config = yaml.safe_load(config_path.read_text(encoding='utf-8-sig'))
    root = (config_path.parent / config['documents']['folder']).resolve()
    output = (config_path.parent / config['knowledge_base']['output']).resolve()
    if not root.is_dir():
        raise ValueError('Document folder not found; check local configuration.')
    if output.exists():
        raise FileExistsError('Choose a new snapshot filename; existing DB preserved.')
    recursive = config['documents'].get('recursive', True)
    paths = sorted(p for p in (root.rglob('*') if recursive else root.iterdir())
                   if p.is_file() and p.suffix.lower() == '.pdf' and p.resolve().is_relative_to(root))
    if not paths:
        raise ValueError('No PDF files found.')
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(suffix='.db', dir=output.parent)
    os.close(fd)
    count = pages = skipped = duplicates = rejected = documents = 0
    seen = set()
    try:
        with closing(sqlite3.connect(temp)) as db, db:
            db.execute('CREATE TABLE facts(id TEXT PRIMARY KEY, subject TEXT, predicate TEXT, object TEXT, text TEXT, source TEXT)')
            db.execute('CREATE TABLE documents(id TEXT PRIMARY KEY, sha256 TEXT UNIQUE, pages INTEGER)')
            db.execute('CREATE TABLE kb_version(version TEXT)')
            db.execute("INSERT INTO kb_version VALUES ('0.6')")
            db.execute('CREATE TABLE rejected_chunks(source TEXT, reason TEXT)')
            db.execute('CREATE TABLE source_catalog(doc_id TEXT PRIMARY KEY, title TEXT)')
            db.execute('CREATE TABLE build_stats(key TEXT PRIMARY KEY, value INTEGER)')
            for doc_number, path in enumerate(paths, 1):
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                if digest in seen:
                    duplicates += 1
                    continue
                seen.add(digest)
                doc = f'DOC-{doc_number:04d}'
                try:
                    reader = PdfReader(path)
                    texts = [page.extract_text() or '' for page in reader.pages]
                except Exception:
                    raise RuntimeError(f'{doc}: PDF extraction failed; snapshot not published.') from None
                db.execute('INSERT INTO documents VALUES (?,?,?)', (doc, digest, len(texts)))
                documents += 1
                # Filename for local display only; never included in outbound evidence.
                db.execute('INSERT INTO source_catalog VALUES (?,?)',(doc,path.stem))
                for number, text in enumerate(texts, 1):
                    pages += 1
                    if not text.strip():
                        skipped += 1
                        continue
                    page_id = f'{doc}-P{number:04d}'
                    for part, fragment in enumerate(chunks(text), 1):
                        reason = privacy_reason(fragment)
                        if reason:
                            rejected += 1
                            db.execute('INSERT INTO rejected_chunks VALUES (?,?)',(page_id,reason))
                            continue
                        chunk_id = f'{page_id}-C{part:03d}'
                        db.execute('INSERT INTO facts VALUES (?,?,?,?,?,?)',
                                   (chunk_id, page_id, 'containsChunk', chunk_id, fragment, page_id))
                        count += 1
                print(f'{doc}: {len(texts)} pages processed')
            if not count:
                raise ValueError('No usable text extracted; OCR or review required.')
            options = config.get('embeddings', {})
            index(db, embeddings=options.get('enabled', False), model=options.get('model', MODEL))
            ontology = config.get('ontology', {})
            if ontology.get('enabled', False):
                from ontology_engine import build_ontology
                build_ontology(db, cloud=ontology.get('cloud_extraction', False))
            db.executemany('INSERT INTO build_stats VALUES (?,?)', [
                ('documents', documents), ('pages',pages), ('chunks',count),
                ('rejected',rejected), ('duplicates',duplicates), ('empty_pages',skipped)])
            if db.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                raise RuntimeError('Database integrity check failed.')
        if output.exists():
            raise FileExistsError('Snapshot already exists.')
        # Publish without replacing an existing snapshot, on the same filesystem.
        os.link(temp, output)
    finally:
        Path(temp).unlink(missing_ok=True)
    print(f'KB ready: {documents} documents, {pages} pages, {count} chunks, '
          f'{duplicates} duplicates, {skipped} empty pages, {rejected} rejected chunks.')
    print('Build complete. Cloud extraction occurs only if explicitly enabled; embedding model may download on first use.')
