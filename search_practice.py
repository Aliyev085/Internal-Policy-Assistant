import math
from dotenv import load_dotenv
from google import genai
from chunking import create_chunks

load_dotenv()
client = genai.Client()

EMBEDDING_MODEL = "gemini-embedding-001"

def embed_texts(text):
    result=client.models.embed_content(
        model = EMBEDDING_MODEL,
        contents = text
    )
    vectors=[]
    

    vectors = []
    for embedding in result.embeddings:
        vectors.append(embedding.values)
    return vectors
    
def cosine_similarity(a,b):
    dot=0
    length_a=0
    length_b=0

    for i in range(len(a)):
        dot += a[i] * b[i]
        length_a += a[i] * a[i]
        length_b +=b[i] * b[i]

    return dot / (math.sqrt(length_a)*math.sqrt(length_b))



def search(question,chunks,chunk_vectors,top_k=3):
    question_vector = embed_texts(question)[0]
    results=[]
    for i in range(len(chunks)):
        score = cosine_similarity(chunk_vectors[i],question_vector)
        results.append({
             "score": score,
            "source":chunks[i]["source"],
            "text":chunks[i]["text"]
        
            
        })
    results.sort(key=lambda r: r["score"], reverse=True)
    return results [:top_k]



if __name__ == "__main__":
    chunks = create_chunks()
    texts = []

    for chunk in chunks:
        texts.append(chunk["text"])

    chunk_vectors = embed_texts(texts)

    question = "How many days can I work from home?"
    top_results = search(question,chunks,chunk_vectors)

    print("Question:", question)

    for r in top_results:
        print(round(r["score"], 3), "|", r["source"], "|", r["text"])