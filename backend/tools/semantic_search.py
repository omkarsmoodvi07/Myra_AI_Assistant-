import os
import chromadb
from chromadb.utils import embedding_functions
try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

# 1. Initialize a dedicated Vector Database just for your files
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Myra_File_Index")
client = chromadb.PersistentClient(path=DB_PATH)

# We use Chroma's default local embedding function. It is lightning fast, 
# incredibly accurate, and completely bypasses cloud API limits.
ef = embedding_functions.DefaultEmbeddingFunction()
collection = client.get_or_create_collection(name="semantic_file_system", embedding_function=ef)

def chunk_text(text, chunk_size=1000, overlap=100):
    """Slices large texts into small, highly accurate chunks with slight overlap."""
    chunks = []
    for i in range(0, len(text), chunk_size - overlap):
        chunks.append(text[i:i + chunk_size])
    return chunks

def scan_workspace(folder_path):
    """
    Scans a folder, reads the files, chunks them, and stores them in the Vector Database.
    Myra uses this to 'memorize' your datasets.
    """
    if not os.path.exists(folder_path):
        return f"Error: The folder path '{folder_path}' does not exist."

    files_indexed = 0
    total_chunks = 0

    print(f"[Semantic Search] Initiating high-speed scan of: {folder_path}")

    for root, dirs, files in os.walk(folder_path):
        for file in files:
            file_path = os.path.join(root, file)
            text_content = ""

            # Parse Text/Markdown/Python Files
            if file.endswith(('.txt', '.md', '.py', '.csv', '.json')):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        text_content = f.read()
                except:
                    continue # Skip unreadable files silently to maintain speed

            # Parse PDF Files
            elif file.endswith('.pdf') and PyPDF2:
                try:
                    with open(file_path, 'rb') as f:
                        reader = PyPDF2.PdfReader(f)
                        for page in reader.pages:
                            text_content += page.extract_text() + "\n"
                except:
                    continue

            # If we extracted text, slice it up and memorize it!
            if text_content.strip():
                chunks = chunk_text(text_content)
                ids = [f"{file}_chunk_{i}" for i in range(len(chunks))]
                metadatas = [{"source": file_path, "filename": file} for _ in chunks]
                
                # Upsert to ChromaDB (Updates existing files, adds new ones)
                collection.upsert(documents=chunks, metadatas=metadatas, ids=ids)
                
                files_indexed += 1
                total_chunks += len(chunks)

    return f"Scan Complete! Memorized {files_indexed} files across {total_chunks} highly accurate data chunks."

def search_documents(query, top_k="3"):
    """
    Performs a high-speed semantic vector search across all memorized files.
    """
    try:
        results_count = int(top_k)
    except:
        results_count = 3

    print(f"[Semantic Search] Calculating vector math for query: '{query}'")
    
    results = collection.query(
        query_texts=[query],
        n_results=results_count
    )

    if not results['documents'][0]:
        return f"I searched my database but could not find any files matching the context of: '{query}'"

    # Format the exact findings for Myra's brain
    summary = f"Semantic Search Results for '{query}':\n\n"
    
    for i in range(len(results['documents'][0])):
        snippet = results['documents'][0][i].replace('\n', ' ').strip()
        metadata = results['metadatas'][0][i]
        filename = metadata.get('filename', 'Unknown File')
        filepath = metadata.get('source', 'Unknown Path')
        
        summary += f"{i+1}. [FILE: {filename}]\n"
        summary += f"   - Path: {filepath}\n"
        summary += f"   - Exact Snippet: \"...{snippet[:500]}...\"\n\n"

    summary += "Use this exact data to answer the user's question. Do not make up information."
    return summary

if __name__ == "__main__":
    # Test it locally! Change the path to a folder on your computer that has some text files.
    # print(scan_workspace(r"C:\Your\Path\Here"))
    # print(search_documents("What is machine learning?"))
    pass