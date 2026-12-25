import os
import numpy as np
import psycopg
from pgvector.psycopg import register_vector
from dotenv import load_dotenv
from app.chunking import create_chunks
from app.search import embed_texts

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")


def ingest():
    chunks = create_chunks()

    texts = []
    for chunk in chunks:
        texts.append(chunk["text"])
    vectors = embed_texts(texts)

    with psycopg.connect(DATABASE_URL) as conn:
        register_vector(conn)

        conn.execute("DROP TABLE IF EXISTS chunks")
        conn.execute("""
            CREATE TABLE chunks (
                id SERIAL PRIMARY KEY,
                source TEXT NOT NULL,
                text TEXT NOT NULL,
                embedding VECTOR(3072)
            )
        """)

        for i in range(len(chunks)):
            conn.execute(
                "INSERT INTO chunks (source, text, embedding) VALUES (%s, %s, %s)",
                (chunks[i]["source"], chunks[i]["text"], np.array(vectors[i]))
            )

    print("Saved", len(chunks), "chunks to the database.")


if __name__ == "__main__":
    ingest()