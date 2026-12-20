import math
from dotenv import load_dotenv
from google import genai

load_dotenv()
client=genai.Client()


sentences = [
    "How many vacation days do I get?",
    "How much paid holiday do I have?",
    "Passwords must be at least 12 characters long.",
]


result = client.models.embed_content(
    model="gemini-embedding-001",
    contents=sentences

)

vectors=[]

for embedding in result.embeddings:
    vectors.append(embedding.values)

def cosine_similarity(a,b):
    dot = 0
    length_a = 0
    length_b = 0

    for i in range(len(a)):
        dot += a[i]* b[i]
        length_a+=a[i]*a[i]
        length_b+=b[i]*b[i]

    return dot/math.sqrt(length_a)*math.sqrt(length_b)



score_12 = cosine_similarity(vectors[0], vectors[1])
score_13 = cosine_similarity(vectors[0], vectors[2])

if score_12 > score_13:
    print("Sentence 1 is more similar to sentence 2")
else:
    print("Sentence 1 is more similar to sentence 3")
