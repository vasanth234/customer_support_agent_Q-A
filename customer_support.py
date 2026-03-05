# ==============================
# customer_support.py (UPDATED)
# ==============================

from qdrant_client import QdrantClient
from qdrant_client.http import models

from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_core.messages import HumanMessage

from typing import TypedDict, List
from langgraph.graph import StateGraph, START, END
from dotenv import load_dotenv
import os
import uuid

# ==============================
# Step 0: Load Environment
# ==============================
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# ==============================
# Step 1: Connect to Qdrant
# ==============================
client = QdrantClient(url="http://localhost:6333")
print("Collections in Qdrant:", client.get_collections())

# ==============================
# Step 2: Initialize Models
# ==============================

# IMPORTANT: Explicitly set embedding model (1536 dimensions)
embeddings = OpenAIEmbeddings(
    model="text-embedding-3-small",
    api_key=OPENAI_API_KEY
)

chat_model = ChatOpenAI(
    model="gpt-4.1-mini",
    temperature=0,
    api_key=OPENAI_API_KEY
)

def embed_text(text: str) -> List[float]:
    return embeddings.embed_query(text)

# ==============================
# Step 3: Create Collection (Safe)
# ==============================
collection_name = "sut_docs"

existing_collections = [c.name for c in client.get_collections().collections]

if collection_name not in existing_collections:
    client.create_collection(
        collection_name=collection_name,
        vectors_config=models.VectorParams(
            size=1536,  # MUST match embedding model
            distance=models.Distance.COSINE,
        ),
    )
    print(f"Created collection: {collection_name}")

# ==============================
# Step 4: Upload Sample Docs
# ==============================
sample_docs = [
    "To reset your password, go to login page and click 'Forgot Password'.",
    "Connect Product X to Wi-Fi via Settings > Network.",
    "Device not connecting to Wi-Fi. Reset router and reconnect."
]

points = []

for idx, text in enumerate(sample_docs):
    vector = embed_text(text)

    points.append(
        models.PointStruct(
            id=idx,  # ✅ FIXED: integer ID (NOT string)
            vector=vector,
            payload={"text": text}
        )
    )

client.upsert(
    collection_name=collection_name,
    points=points
)

print("Sample documents uploaded.")

# ==============================
# Step 5: System Prompt
# ==============================
system_prompt = """
You are a highly skilled customer support assistant for Product X. 
You explain solutions in a professional, persuasive, and engaging manner.

Guidelines:
1. Only use information from the documents.
2. Answer as if presenting to an audience — clear, confident, and memorable.
3. Include step-by-step guidance and highlight key details.
4. Add short professional comments to make instructions easier to follow.
5. If the answer is not in the documents, say politely: "I am unable to answer this from the available documents."
6. Make your answers appealing for interviews, presentations, or demos.
7. Use positive, encouraging language to keep the user confident in the solution.
"""

# ==============================
# Step 6: Define State Schema
# ==============================
class SupportState(TypedDict):
    user_question: str
    retrieved_chunks: List[str]
    answer: str
    entities: List[str]

# ==============================
# Step 7: Graph Nodes
# ==============================
def retrieve_docs(state: SupportState) -> dict:
    q_vector = embed_text(state["user_question"])

    search_result = client.query_points(
        collection_name=collection_name,
        query=q_vector,   # ✅ PASS VECTOR DIRECTLY
        limit=3,
        with_payload=True,
    )

    chunks = [point.payload["text"] for point in search_result.points]

    return {"retrieved_chunks": chunks}

def answer_question(state: SupportState) -> dict:
    context = "\n\n".join(state["retrieved_chunks"])

    prompt = f"""
{system_prompt}

Context:
{context}

Question:
{state['user_question']}
"""

    response = chat_model.invoke([HumanMessage(content=prompt)])
    return {"answer": response.content}


def extract_entities(state: SupportState) -> dict:
    prompt = f"Extract key entities as a comma-separated list:\n{state['answer']}"
    response = chat_model.invoke([HumanMessage(content=prompt)])
    entities = [e.strip() for e in response.content.split(",")]
    return {"entities": entities}

# ==============================
# Step 8: Build Graph
# ==============================
graph = StateGraph(SupportState)

graph.add_node("retrieve_docs", retrieve_docs)
graph.add_node("answer_question", answer_question)
graph.add_node("extract_entities", extract_entities)

graph.add_edge(START, "retrieve_docs")
graph.add_edge("retrieve_docs", "answer_question")
graph.add_edge("answer_question", "extract_entities")
graph.add_edge("extract_entities", END)

compiled = graph.compile()

# ==============================
# Step 9: Run
# ==============================
if __name__ == "__main__":
    user_question = input("Ask a question about Product X: ")

    initial_state = {
        "user_question": user_question,
        "retrieved_chunks": [],
        "answer": "", 
        "entities": []
    }

    result = compiled.invoke(initial_state)

    print("\n--- StateGraph Result ---")
    print("Answer:", result["answer"])
    print("Entities:", result["entities"])