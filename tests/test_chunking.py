from app.load_documents import load_documents
from app.chunking import create_chunks, split_into_chunks


def test_loads_three_documents():
    docs = load_documents()
    assert len(docs) == 3


def test_creates_17_chunks():
    chunks = create_chunks()
    assert len(chunks) == 17


def test_titles_and_empty_lines_are_skipped():
    document = {"source": "test.md", "text": "# Title\n\nRule one.\n\nRule two."}
    chunks = split_into_chunks(document)
    assert len(chunks) == 2
    assert chunks[0]["text"] == "Rule one."


def test_every_chunk_keeps_its_source():
    for chunk in create_chunks():
        assert chunk["source"].endswith(".md")