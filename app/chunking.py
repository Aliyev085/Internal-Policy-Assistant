from app.load_documents import load_documents
def split_into_chunks(document):
    chunks=[]
    lines = document["text"].split("\n")

    for line in lines:
        line = line.strip()
        if line == "" or line.startswith("#"):
            continue

        chunks.append({"source":document["source"], "text": line})

    return chunks



def create_chunks():
    all_chunks=[]

    for document in load_documents():
        all_chunks.extend(split_into_chunks(document))

    return all_chunks


if __name__ == "__main__":
    chunks=create_chunks()
    print("Total chunks:", len(chunks))

    for chunk in chunks:
        print(chunk["source"],"|",chunk["text"])