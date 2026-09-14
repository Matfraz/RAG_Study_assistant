import time
from pathlib import Path
import streamlit as st
import inngest
import os
import requests
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="RAG AI Assistant", page_icon="🧠", layout="wide")

st.markdown("""
<style>
    .stButton>button {
        width: 100%;
        border-radius: 8px;
        background-color: #4CAF50;
        color: white;
        font-weight: bold;
    }
    .stTextInput>div>div>input {border-radius: 8px;}
    .answer-box {
        padding: 20px;
        background-color: #2b2b2b;
        border-left: 5px solid #4CAF50;
        border-radius: 5px;
        margin-bottom: 15px;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def get_inngest_client() -> inngest.Inngest:
    return inngest.Inngest(app_id="rag_ai", is_production=False)

def save_uploaded_pdf(file) -> Path:
    uploads_dir = Path("uploads")
    uploads_dir.mkdir(parents=True, exist_ok=True)
    file_path = uploads_dir / file.name
    file_path.write_bytes(file.getbuffer())
    return file_path

def send_rag_ingest_event(pdf_path: Path) -> None:
    client = get_inngest_client()
    client.send_sync(
        inngest.Event(
            name="rag/ingest_pdf",
            data={
                "pdf_path": str(pdf_path.resolve()),
                "source_id": pdf_path.name,
            },
        )
    )

def send_rag_query_event(question: str, top_k: int) -> str:
    client = get_inngest_client()
    result = client.send_sync(
        inngest.Event(
            name="rag/query_pdf_ai",
            data={
                "question": question,
                "top_k": top_k,
            },
        )
    )
    return result[0]

def _inngest_api_base() -> str:
    return os.getenv("INNGEST_API_BASE", "http://127.0.0.1:8288/v1")

def fetch_runs(event_id: str) -> list[dict]:
    url = f"{_inngest_api_base()}/events/{event_id}/runs"
    resp = requests.get(url)
    resp.raise_for_status()
    return resp.json().get("data", [])

def wait_for_run_output(event_id: str, timeout_s: float = 120.0, poll_interval_s: float = 0.5) -> dict:
    start = time.time()
    last_status = None
    while True:
        runs = fetch_runs(event_id)
        if runs:
            run = runs[0]
            status = run.get("status")
            last_status = status or last_status
            if status in ("Completed", "Succeeded", "Success", "Finished"):
                return run.get("output") or {}
            if status in ("Failed", "Cancelled"):
                raise RuntimeError(f"Function run {status}")
        if time.time() - start > timeout_s:
            raise TimeoutError(f"Timed out waiting for run output (last status: {last_status})")
        time.sleep(poll_interval_s)

st.title("🧠 Your personal RAG Assistant")
st.markdown("---")

col1, col2 = st.columns([1, 2], gap="large")

with col1:
    st.subheader("📂 Load Documents")
    st.info("Add a PDF to expand the RAG knowledge base.")
    uploaded = st.file_uploader("", type=["pdf"], accept_multiple_files=False)
    
    if uploaded is not None:
        with st.spinner("Preparation of the document..."):
            path = save_uploaded_pdf(uploaded)
            send_rag_ingest_event(path)
            time.sleep(0.3)
        st.success(f"Document ready: {path.name} ✅")

with col2:
    st.subheader("💬 Ask to your assistant")
    with st.form("rag_query_form", clear_on_submit=False):
        question = st.text_input("Write here your question:")
        
        col_k, col_btn = st.columns([1, 2])
        with col_k:
            top_k = st.number_input("Fragments to look for", min_value=1, max_value=20, value=5, step=1)
        with col_btn:
            st.markdown("<br>", unsafe_allow_html=True)
            submitted = st.form_submit_button("Looking for answer 🔍")

        if submitted and question.strip():
            with st.spinner("Document analysis and generation in progress..."):
                event_id = send_rag_query_event(question.strip(), int(top_k))
                output = wait_for_run_output(event_id)
                answer = output.get("answer", "")
                sources = output.get("sources", [])

            st.markdown("### ✨ Answer")
            st.markdown(f'<div class="answer-box">{answer or "(No answer found)"}</div>', unsafe_allow_html=True)
            
            if sources:
                with st.expander("📚 Sources used"):
                    for s in sources:
                        st.write(f"- {s}")