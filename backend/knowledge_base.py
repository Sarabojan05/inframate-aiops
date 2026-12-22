import os
from pathlib import Path

import chromadb
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

RUNBOOK_DIR = BASE_DIR / "runbooks"

CHROMA_PATH = Path(
    os.getenv("CHROMA_DB_PATH", "./data/chromadb")
)

if not CHROMA_PATH.is_absolute():
    CHROMA_PATH = BASE_DIR / CHROMA_PATH

client = chromadb.PersistentClient(
    path=str(CHROMA_PATH)
)

collection = client.get_or_create_collection(
    name="inframate_runbooks"
)


def index_runbooks():
    RUNBOOK_DIR.mkdir(parents=True, exist_ok=True)

    files = list(RUNBOOK_DIR.glob("*.md"))

    if not files:
        return {
            "message": "No runbook files found",
            "indexed": 0,
        }

    documents = []
    ids = []
    metadatas = []

    for file_path in files:
        content = file_path.read_text(
            encoding="utf-8"
        )

        if not content.strip():
            continue

        documents.append(content)
        ids.append(file_path.stem)
        metadatas.append({
            "filename": file_path.name
        })

    if documents:
        collection.upsert(
            documents=documents,
            ids=ids,
            metadatas=metadatas,
        )

    return {
        "message": "Runbooks indexed successfully",
        "indexed": len(documents),
    }


def search_runbooks(question, limit=3):
    if collection.count() == 0:
        return []

    results = collection.query(
        query_texts=[question],
        n_results=min(limit, collection.count()),
    )

    matches = []

    for i, document in enumerate(
        results["documents"][0]
    ):
        matches.append({
            "content": document,
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i],
        })

    return matches
