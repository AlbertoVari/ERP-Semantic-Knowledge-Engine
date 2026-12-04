import streamlit as st
from explorer import ask
from pathlib import Path

st.title('ERP Semantic Knowledge Explorer')
st.caption('Local snapshot · source references · optional OpenAI')
default = 'kb/TSE_Knowledge_v001.db' if Path('kb/TSE_Knowledge_v001.db').is_file() else 'demo.db'
path = st.text_input('Local snapshot', default)
question = st.text_area('ERP question')
if st.button('Search'):
    try:
        st.text(ask(path, question))
    except Exception:
        st.error('Search unavailable or blocked by policy. Check local configuration and API settings.')
