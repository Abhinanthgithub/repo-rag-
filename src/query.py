import chromadb
import ollama

DB_PATH = "./chroma_repo_db"
EMBED_MODEL = "nomic-embed-text"
CHAT_MODEL = "qwen2:7b"  # Swap with whatever local model you have pulled

client = chromadb.PersistentClient(path=DB_PATH)
collection = client.get_collection(name="repo_knowledge")

def ask_repo(question: str, filter_type: str = None, top_k: int = 5):
    # 1. Embed the question
    q_emb = ollama.embeddings(model=EMBED_MODEL, prompt=question)["embedding"]

    # 2. Retrieve from ChromaDB (optionally filtered by type)
    where_clause = {"type": filter_type} if filter_type else None
    results = collection.query(
        query_embeddings=[q_emb],
        n_results=top_k,
        where=where_clause
    )

    # 3. Format context with clear source tags
    context_blocks = []
    for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
        if meta["type"] == "commit":
            header = f"[COMMIT {meta['hash']} | {meta['date']}]"
        else:
            header = f"[FILE {meta['file']} ({meta['type']})]"
        context_blocks.append(f"{header}\n{doc}")

    context = "\n\n---\n\n".join(context_blocks)

    # 4. Prompt the LLM with strict grounding rules
    system_prompt = (
        "You are an expert software architecture assistant. Answer the user's question "
        "using ONLY the provided repository context (commits, docs, and code). "
        "Always cite the exact commit hash or file path in your answer. "
        "If the context doesn't contain the answer, say so clearly."
    )

    response = ollama.chat(
        model=CHAT_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"}
        ]
    )
    return response["message"]["content"]

if __name__ == "__main__":
    print("Repo Architecture Q&A (type 'exit' to quit)")
    print("Tip: Prefix with '/commit ' or '/code ' or '/doc ' to filter search.\n")
    while True:
        user_input = input("Ask > ").strip()
        if user_input.lower() in ("exit", "quit"):
            break
        
        filter_type = None
        if user_input.startswith("/commit "):
            filter_type, user_input = "commit", user_input[8:]
        elif user_input.startswith("/code "):
            filter_type, user_input = "code", user_input[6:]
        elif user_input.startswith("/doc "):
            filter_type, user_input = "doc", user_input[5:]

        print("\n" + ask_repo(user_input, filter_type=filter_type) + "\n")