from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client()


result = client.models.embed_content(
    model="gemini-embedding-001",
    contents="How many vacation days do I get?"
)

vector = result.embeddings[0].values
print("Length:", len(vector))
print("First 5 numbers:", vector[:5])

for i in result.embeddings[0].values:
    print (i)