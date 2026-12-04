"""Local multilingual embedding index and evidence-linked concept graph."""
import re
from functools import lru_cache

MODEL = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
CONCEPTS = {
    'fatturazione': r'\bfattur\w*',
    'prima nota': r'\bprima\s+nota\b',
    'scadenziario': r'\bscadenz\w*',
    'chiusura effetti': r'\bchiusura\s+(?:degli\s+)?effetti\b',
    'causale contabile': r'\bcausal\w*',
    'portafoglio': r'\bportafogli\w*',
    'anagrafica azienda': r'\banagrafica\s+azienda\b',
    'banche aziendali': r'\bbanche\s+aziendali\b',
    'piano dei conti': r'\bpiano\s+dei\s+conti\b',
    'IVA': r'\biva\b',
    'ritenute': r'\britenut\w*',
    'insoluti': r'\binsolut\w*',
    'pagamenti': r'\bpagament\w*',
    'cespiti': r'\bcespit\w*',
    'bilanci': r'\bbilanc\w*',
    'Intrastat': r'\bintrastat\b',
    'rappresentante legale': r'\brappresentante\s+legale\b',
    'descrizione aggiuntiva': r'\bdescrizione\s+aggiuntiva\b',
    'F24': r'\bf24\b',
    'magazzino': r'\bmagazzin\w*',
    'ordini': r'\bordin[ei]\b',
}
def concepts(text):
    return [label for label, pattern in CONCEPTS.items() if re.search(pattern, text, re.I)]

@lru_cache(maxsize=2)
def encoder(model=MODEL):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(model, trust_remote_code=False, device='cpu')

def embed(texts, model=MODEL):
    import numpy as np
    return np.asarray(encoder(model).encode(texts, normalize_embeddings=True,
                      show_progress_bar=len(texts)>10), dtype='<f4')

def index(db, embeddings=False, model=MODEL):
    from itertools import combinations
    db.executescript('''
    CREATE TABLE entities(id TEXT PRIMARY KEY, label TEXT NOT NULL, kind TEXT NOT NULL);
    CREATE TABLE mentions(entity_id TEXT, fact_id TEXT, PRIMARY KEY(entity_id,fact_id));
    CREATE TABLE relationships(subject TEXT, predicate TEXT, object TEXT, fact_id TEXT,
       PRIMARY KEY(subject,predicate,object,fact_id));
    CREATE TABLE embeddings(fact_id TEXT PRIMARY KEY, vector BLOB NOT NULL);
    CREATE TABLE index_settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
    ''')
    rows = db.execute('SELECT id,text FROM facts ORDER BY id').fetchall()
    for fid, body in rows:
        labels = concepts(body)
        for label in labels:
            db.execute('INSERT OR IGNORE INTO entities VALUES (?,?,?)',(label,label,'ERPConcept'))
            db.execute('INSERT INTO mentions VALUES (?,?)',(label,fid))
        for a,b in combinations(sorted(labels),2):
            db.execute('INSERT INTO relationships VALUES (?,?,?,?)',(a,'coOccursWith',b,fid))
    if embeddings:
        vectors = embed([r[1] for r in rows], model)
        db.executemany('INSERT INTO embeddings VALUES (?,?)',[(r[0],v.tobytes()) for r,v in zip(rows,vectors)])
        db.execute('INSERT INTO index_settings VALUES (?,?)',('model',model))
        db.execute('INSERT INTO index_settings VALUES (?,?)',('dimension',str(vectors.shape[1])))
    return len(rows)

def rank(db, rows, question, mode='hybrid'):
    import math
    tokens = lambda s: set(re.findall(r'\w{3,}',s.casefold())) - {'che','per','con','della','delle','come','quale','sono','utilizzare','del','degli','una'}
    q = tokens(question)
    lexical = {r['id']:len(q & tokens(r['text'])) / max(1,len(q)) for r in rows}
    semantic = {}
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if mode != 'lexical' and 'index_settings' in tables:
        settings = dict(db.execute('SELECT key,value FROM index_settings'))
        if 'model' in settings:
            import numpy as np
            v = embed([question],settings['model'])[0]
            for fid,blob in db.execute('SELECT fact_id,vector FROM embeddings'):
                other = np.frombuffer(blob,dtype='<f4')
                if other.shape != v.shape:
                    raise ValueError('Embedding dimension mismatch')
                semantic[fid] = float(other @ v)
    def score(r):
        fid=r['id']
        return 0.45*lexical[fid]+0.55*max(0,semantic[fid]) if semantic else lexical[fid]
    seeds = [r for r in sorted(rows,key=score,reverse=True)
             if lexical[r['id']]>0 or semantic.get(r['id'],0)>=0.35][:4]
    if mode=='lexical' or 'mentions' not in tables or not seeds:
        return seeds
    ids={r['id'] for r in seeds}
    mentions=list(db.execute('SELECT entity_id,fact_id FROM mentions'))
    nodes={a for a,b in mentions if b in ids}
    nodes.update(concepts(question))
    if mode == 'ontology' and 'rdf_triples' in tables:
        # Traverse materialized OWL relatedTo links, with one bounded expansion.
        import hashlib
        prefix='https://example.org/erp-knowledge#'
        lookup={('<'+prefix+'concept-'+hashlib.sha256(a.casefold().encode()).hexdigest()[:24]+'>'):a for a,b in mentions}
        active={uri for uri,label in lookup.items() if label in nodes}
        edges=db.execute('SELECT subject,object FROM rdf_triples WHERE predicate=?',('<'+prefix+'relatedTo>',)).fetchall()
        nodes.update(lookup[b] for a,b in edges if a in active and b in lookup)
    related={b for a,b in mentions if a in nodes}
    return seeds + [r for r in sorted(rows,key=score,reverse=True)
                    if r['id'] in related and r['id'] not in ids][:3]
