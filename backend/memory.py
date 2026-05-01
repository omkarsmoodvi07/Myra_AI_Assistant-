import os
import time
from datetime import datetime
import chromadb

# ── 1. DATABASE SETUP ──
# This creates a hidden folder called "myra_chromadb" on your PC to store memories permanently.
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "myra_chromadb")
client = chromadb.PersistentClient(path=DB_PATH)

collection_name = "myra_long_term_memory"

try:
    # Gets the existing database, or creates a new one if this is the first time running
    collection = client.get_or_create_collection(name=collection_name)
except Exception as e:
    print(f"Error initializing memory: {e}")

# ── 2. SAVE MEMORY ──
def save_memory(role, text):
    """Converts text to vectors and saves it to the local hard drive."""
    if not text or len(text.strip()) < 2:
        return
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    doc_id = f"{role}_{time.time()}"
    
    # Store the role (User/Myra) and the exact time it happened
    metadata = {"role": role, "timestamp": timestamp}
    
    collection.add(
        documents=[text],
        metadatas=[metadata],
        ids=[doc_id]
    )

# ── 3. RECALL MEMORY ──
def retrieve_memory(query, n_results=3):
    """Searches the entire database for the top 3 most relevant past conversations."""
    try:
        count = collection.count()
        if count == 0:
            return "" # Nothing to remember yet
            
        # Don't ask for 3 memories if she only has 1 saved so far
        limit = min(n_results, count)
        
        results = collection.query(
            query_texts=[query],
            n_results=limit
        )
        
        if not results['documents'] or not results['documents'][0]:
            return ""
            
        memory_strings = []
        for i in range(len(results['documents'][0])):
            doc = results['documents'][0][i]
            meta = results['metadatas'][0][i]
            memory_strings.append(f"[{meta['timestamp']}] {meta['role'].upper()}: {doc}")
            
        return "\n".join(memory_strings)
        
    except Exception as e:
        print(f"Memory Retrieval Error: {e}")
        return ""

# ── 4. MEMORY MANAGEMENT TOOLS ──
def clear_memory():
    """Completely wipes Myra's long-term memory."""
    try:
        client.delete_collection(name=collection_name)
        global collection
        collection = client.create_collection(name=collection_name)
        return "Memory completely wiped. I have forgotten everything."
    except Exception as e:
        return f"Error clearing memory: {e}"

def show_memory():
    """Returns how many memories are currently stored."""
    return f"I currently have {collection.count()} thoughts and memories stored securely on this PC."