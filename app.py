import streamlit as st
from explorer import ask
st.title('ERP Semantic Knowledge Explorer')
st.caption('Synthetic data prototype')
path = st.text_input('Local snapshot', 'demo.db')
question = st.text_area('ERP question')
if st.button('Search'):
    try:
        st.text(ask(path, question))
    except Exception:
        st.error('Search unavailable or blocked by policy.')
