# 🧠 RAG AI Assistant (Powered by Gemini)

A production-ready Retrieval-Augmented Generation (RAG) application that allows users to chat with their PDF documents. 

**Credits & Inspiration:** 
This project's base architecture and orchestration flow were heavily inspired by the excellent tutorial from [Tech With Tim](https://www.youtube.com/c/TechWithTim). 

### My Customizations & Challenges
While the original tutorial used OpenAI, I challenged myself to completely re-engineer the AI components to use **Google Gemini**. Since the tutorial was specific to OpenAI, I had to fix several code breaks and adapt the architecture on my own:
* **AI Engine Migration**: I replaced OpenAI with the google-genai library. For text embeddings, I used models/gemini-embedding-001 and configured the task type to "RETRIEVAL_DOCUMENT" to get better search results. For the text generation, I used the gemini-3.5-flash-lite model.
* **Solving the Inngest Orchestration Problem**: The original tutorial used a built-in Inngest adapter (ai.openai.Adapter) that only works with OpenAI. Since I was using Gemini, I could not use this adapter. To fix this, I created a custom _generate_answer function using the Gemini client and wrapped it inside a standard Inngest step using ctx.step.run. This allowed me to keep the production-ready features (like automatic retries and logging) without needing the specific OpenAI adapter.
* **Updating the Vector Database (Qdrant)**: The tutorial used an older code structure for the Qdrant database. I updated the database logic to use the modern query_points() method instead of the old search() method. Because of this change, I also had to rewrite the loop that extracts the text and the sources from the results.points payload.
* **Custom UI**: I designed a personalized frontend using Streamlit, featuring a split-pane layout for seamless document uploading and querying.  

### Tech Stack
* **Frontend:** Streamlit
* **Backend:** FastAPI, Python 3.12
* **AI & Embeddings:** Google Gemini (`gemini-3.5-flash-lite`)
* **Vector Database:** Qdrant (Local Docker instance)
* **Orchestration & Background Jobs:** Inngest
* **Document Processing:** LlamaIndex

---

### How to Run the Project Locally

**1. Prerequisites**
* Python 3.12+ (Using `uv` as the package manager)
* Node.js (for the Inngest CLI)
* Docker (for the Qdrant database)
* A Google Gemini API Key

**2. Environment Variables**
Create a `.env` file in the root directory and add your key:
`GEMINI_API_KEY="your_api_key_here"`

**3. Start the Vector Database (Qdrant)**
Run the database locally using Docker:
docker run -d --name qdrantRagDb -p 6333:6333 -v "$(pwd)/qdrant_storage:/qdrant/storage" qdrant/qdrant

**4. Start the Backend API (FastAPI)**
In a new terminal window, start the server:

uv run uvicorn main:app

**5. Start the Inngest Orchestration Server**
In a new terminal window, start Inngest to handle background events and retries:

npx inngest-cli@latest dev -u [http://127.0.0.1:8000/api/inngest](http://127.0.0.1:8000/api/inngest) --no-discovery


**6. Launch the User Interface**
In a final terminal window, start the Streamlit app:

uv run streamlit run streamlit_UI.py

Open the provided Local URL in your browser to start chatting with your PDFs!
