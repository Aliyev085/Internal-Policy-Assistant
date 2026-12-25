from pathlib import Path

DATA_FOLDER = Path(__file__).parent.parent / "data"

def load_documents():
    documents=[]

    for file_path in DATA_FOLDER.glob("*.md"):
        text = file_path.read_text(encoding="utf-8")
        documents.append({"source":file_path.name, "text":text})

    return documents


if __name__ == "__main__":
    docs = load_documents()
    for doc in docs:
        print(doc["source"], "-", len(doc["text"]), "characters")
