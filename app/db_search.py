import os
import numpy as np
import psycopg
from pgvector.psycopg import register_vector
from dotenv import load_dotenv
from app.search import embed_texts
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")


def search_db(question, top_k=3):
    question_vector = np.array(embed_texts([question])[0])

    with psycopg.connect(DATABASE_URL) as conn:
        register_vector(conn)
        rows = conn.execute(
            """
            SELECT source, text, 1 - (embedding <=> %s) AS score
            FROM chunks
            ORDER BY embedding <=> %s
            LIMIT %s
            """,
            (question_vector, question_vector, top_k)
        ).fetchall()

    results = []
    for row in rows:
        results.append({"source": row[0], "text": row[1], "score": row[2]})
    return results


if __name__ == "__main__":
    question = "How many days can I work from home?"
    print("Question:", question)
    for r in search_db(question):
        print(round(r["score"], 3), "|", r["source"], "|", r["text"])