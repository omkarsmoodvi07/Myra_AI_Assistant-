import os
import shutil
from tools.safety import safety_check

def create_file(path, content=""):
    with open(path, 'w') as f:
        f.write(content)
    return f"File created: {path}"

def read_file(path):
    try:
        with open(path, 'r') as f:
            return f.read()
    except FileNotFoundError:
        return f"Error: File '{path}' not found."

def delete_file(path):
    if not safety_check(f"delete file '{path}'"):
        return "Cancelled."
    try:
        os.remove(path)
        return f"Deleted: {path}"
    except Exception as e:
        return f"Error: {e}"

def copy_file(src, dst):
    try:
        shutil.copy2(src, dst)
        return f"Copied {src} → {dst}"
    except Exception as e:
        return f"Error: {e}"

def move_file(src, dst):
    if not safety_check(f"move '{src}'"):
        return "Cancelled."
    try:
        shutil.move(src, dst)
        return f"Moved {src} → {dst}"
    except Exception as e:
        return f"Error: {e}"

def create_folder(path):
    os.makedirs(path, exist_ok=True)
    return f"Folder created: {path}"

def delete_folder(path):
    if not safety_check(f"delete folder '{path}' and ALL its contents"):
        return "Cancelled."
    try:
        shutil.rmtree(path)
        return f"Folder deleted: {path}"
    except Exception as e:
        return f"Error: {e}"

def list_files(path="."):
    try:
        items = os.listdir(path)
        return "\n".join(items) if items else "Empty folder."
    except Exception as e:
        return f"Error: {e}"

def rename_file(old, new):
    if not safety_check(f"rename '{old}' to '{new}'"):
        return "Cancelled."
    try:
        os.rename(old, new)
        return f"Renamed: {old} → {new}"
    except Exception as e:
        return f"Error: {e}"