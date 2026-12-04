import os
import sqlite3
from pathlib import Path
from contextlib import closing
import streamlit as st
import yaml
from explorer import ask, retrieve

st.set_page_config(page_title='ERP Semantic Knowledge Explorer', layout='wide')
st.title('ERP Semantic Knowledge Explorer')
st.caption('V0.4 · Knowledge Base locale · Ricerca ibrida')
base = Path(__file__).resolve().parent
cfg = base / 'config.local.yaml'
default = base / 'demo.db'
try:
    if cfg.is_file():
        default = (cfg.parent / yaml.safe_load(cfg.read_text(encoding='utf-8-sig'))['knowledge_base']['output']).resolve()
except Exception:
    st.warning('Configurazione locale non leggibile.')
path = st.sidebar.text_input('Database locale', str(default))
mode = st.sidebar.selectbox('Ricerca', ['hybrid','lexical'], format_func=lambda x: {'hybrid':'Ibrida / grafo','lexical':'Lessicale'}[x])
key = bool(os.getenv('OPENAI_API_KEY'))
st.sidebar.write('Chiave API: presente' if key else 'Chiave API: assente')
cloud = st.sidebar.checkbox('Generazione OpenAI (contenuti autorizzati)', value=False,
                           disabled=not (key and os.getenv('OPENAI_MODEL')))
st.sidebar.caption('La presenza della chiave non verifica la connessione API.')
try:
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro', uri=True)) as db:
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        stats = dict(db.execute('SELECT key,value FROM build_stats')) if 'build_stats' in tables else {}
        stats['chunks'] = db.execute('SELECT count(*) FROM facts').fetchone()[0]
        if 'documents' in tables:
            stats['documents'],stats['pages'] = db.execute('SELECT count(*),coalesce(sum(pages),0) FROM documents').fetchone()
        for table in ('entities','relationships','embeddings'):
            stats[table] = db.execute('SELECT count(*) FROM '+table).fetchone()[0] if table in tables else 0
        titles = dict(db.execute('SELECT doc_id,title FROM source_catalog')) if 'source_catalog' in tables else {}
        rejected = db.execute('SELECT source,reason FROM rejected_chunks').fetchall() if 'rejected_chunks' in tables else []
    st.success('Knowledge Base leggibile')
except (sqlite3.Error, ValueError, OSError):
    st.error('Database non trovato o non leggibile. Verifica la configurazione locale.')
    st.stop()
cols = st.columns(4)
for col, label, name in zip(cols,['Documenti','Pagine','Frammenti','Concetti'],['documents','pages','chunks','entities']):
    col.metric(label,stats.get(name,'—'))
st.caption(f"Relazioni di co-occorrenza: {stats['relationships']} · Embedding: {stats['embeddings']}")
if rejected:
    with st.expander(f'Controllo privacy: {len(rejected)} frammenti esclusi'):
        st.table([{'Fonte':s,'Motivo':r} for s,r in rejected])
question = st.text_area('Domanda applicativa')
if st.button('Cerca', disabled=not question.strip()):
    try:
        with st.spinner('Ricerca nella KB...'):
            rows = retrieve(path, question, mode)
            answer = ask(path, question, mode, cloud=cloud, rows=rows)
        st.subheader('Risposta' if cloud else 'Evidenze locali')
        st.text(answer)
        with st.expander('Fonti recuperate', expanded=True):
            for row in rows:
                source = row['source']
                st.text(source+' · '+titles.get(source.split('-P')[0],''))
                st.text(row['text'])
    except ValueError:
        st.error('Richiesta o contenuto bloccato dalla policy, oppure indice non compatibile.')
    except sqlite3.Error:
        st.error('Errore di lettura SQLite.')
    except Exception as exc:
        # Never display raw exception payloads, paths or credentials.
        name = type(exc).__name__
        messages = {'AuthenticationError':'Autenticazione OpenAI non riuscita.',
                    'RateLimitError':'Limite API o credito insufficiente.',
                    'APIConnectionError':'Connessione OpenAI non disponibile.',
                    'NotFoundError':'Modello API non disponibile.',
                    'ModuleNotFoundError':'Dipendenze mancanti: installa requirements.txt e requirements-semantic.txt.'}
        st.error(messages.get(name,'Elaborazione non riuscita. Verifica modello locale e configurazione API.'))
