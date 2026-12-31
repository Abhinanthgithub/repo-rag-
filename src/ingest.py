import os
import git
import chromadb
import ollama
from pathlib import Path
from git import Repo


# Configuration
REPO_PATH = r"C:\Users\Abhi\Documents\GitHub\DNS_system"  # Change this to a local Git repo
DB_PATH = "./chroma_repo_db"
EMBED_MODEL = "nomic-embed-text"
ALLOWED_EXTENSIONS = {".py", ".js", ".ts", ".c", ".cpp", ".h", ".md", ".sql"}
IGNORE_DIRS = {".git", "node_modules", "venv", "__pycache__", "build", "dist"}

# Initialize ChromaDB
client = chromadb.PersistentClient(path=DB_PATH)
collection = client.get_or_create_collection(name="repo_knowledge")

def get_embedding(text: str):
    response = ollama.embeddings(model=EMBED_MODEL, prompt=text)
    return response["embedding"]

def chunk_text(text: str, chunk_size: int = 1200, overlap: int = 200):
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks

def ingest_git_history(repo_path: str, max_commits: int = 200):
    print("Indexing Git commit history...")
    repo = git.Repo(repo_path)
    for i, commit in enumerate(repo.iter_commits(max_count=max_commits)):
        changed_files = list(commit.stats.files.keys())
        content = (
            f"Commit Hash: {commit.hexsha[:8]}\n"
            f"Author: {commit.author.name}\n"
            f"Date: {commit.committed_datetime.strftime('%Y-%m-%d')}\n"
            f"Files Changed: {', '.join(changed_files[:15])}\n"
            f"Message:\n{commit.message.strip()}"
        )
        collection.upsert(
            ids=[f"commit_{commit.hexsha[:8]}"],
            embeddings=[get_embedding(content)],
            documents=[content],
            metadatas=[{
                "type": "commit",
                "hash": commit.hexsha[:8],
                "date": commit.committed_datetime.strftime("%Y-%m-%d"),
                "author": commit.author.name
            }]
        )
    print(f"Indexed {i + 1} commits.")

def ingest_files(repo_path: str):
    print("Indexing repository files...")
    repo_root = Path(repo_path)
    count = 0
    for file_path in repo_root.rglob("*"):
        if any(part in IGNORE_DIRS for part in file_path.parts):
            continue
        if file_path.is_file() and file_path.suffix in ALLOWED_EXTENSIONS:
            try:
                text = file_path.read_text(encoding="utf-8", errors="ignore")
                if not text.strip():
                    continue
                rel_path = str(file_path.relative_to(repo_root))
                doc_type = "doc" if file_path.suffix == ".md" else "code"
                
                for idx, chunk in enumerate(chunk_text(text)):
                    chunk_content = f"File: {rel_path}\n\n{chunk}"
                    collection.upsert(
                        ids=[f"{rel_path}::chunk_{idx}"],
                        embeddings=[get_embedding(chunk_content)],
                        documents=[chunk_content],
                        metadatas=[{
                            "type": doc_type,
                            "file": rel_path,
                            "chunk": idx
                        }]
                    )
                    count += 1
            except Exception as e:
                print(f"Skipped {file_path}: {e}")
    print(f"Indexed {count} file chunks.")

def get_or_clone_repo(repo_source: str, clone_dir: str = "./repos") -> tuple[str, str]:
    """Accepts a local path OR a GitHub URL. Returns (local_path, repo_name)."""
    if repo_source.startswith(("http://", "https://", "git@")):
        repo_name = repo_source.rstrip("/").split("/")[-1].replace(".git", "")
        local_path = Path(clone_dir) / repo_name

        if (local_path / ".git").exists():
            print(f"Updating existing repo '{repo_name}'...")
            repo = Repo(local_path)
            repo.remotes.origin.pull()
        else:
            print(f"Cloning '{repo_source}'...")
            local_path.parent.mkdir(parents=True, exist_ok=True)
            Repo.clone_from(repo_source, local_path)

        return str(local_path), repo_name

    # Otherwise, treat it as a local folder path
    path = Path(repo_source).resolve()
    return str(path), path.name

if __name__ == "__main__":
    ingest_git_history(REPO_PATH)
    ingest_files(REPO_PATH)
    print("Ingestion complete!")