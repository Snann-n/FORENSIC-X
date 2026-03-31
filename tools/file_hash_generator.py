# tools/file_hash_generator.py
import hashlib
import os
from core.data_bus import data_bus

TOOL_NAME = "File Hash Generator"

def run(**kwargs):
    """
    Generates a hash for a given file and publishes it to the data bus.
    Expects a 'file_path' and optionally an 'algorithm' (e.g., 'md5', 'sha1', 'sha256') in the args dictionary.
    """
    file_path = kwargs.get("file_path")
    algorithm = kwargs.get("algorithm", "sha256").lower() # Default to sha256

    if not file_path or not os.path.exists(file_path):
        return "[TOOL ERROR] Please provide a valid file path."

    if algorithm not in hashlib.algorithms_available:
        return f"[TOOL ERROR] Unsupported hash algorithm: {algorithm}. Available: {sorted(hashlib.algorithms_available)}"

    try:
        hasher = hashlib.new(algorithm)
        with open(file_path, 'rb') as f:
            while chunk := f.read(4096):
                hasher.update(chunk)
        
        hex_digest = hasher.hexdigest()
        
        hash_data = {
            "file_name": os.path.basename(file_path),
            "file_path": file_path,
            "algorithm": algorithm,
            "hash": hex_digest
        }
        
        # Publish to data bus
        data_bus.add_evidence(TOOL_NAME, "file_hashes", [hash_data])
        
        output = f"{algorithm.upper()} Hash for: {hash_data['file_name']}\n"
        output += "========================================\n"
        output += f"{hex_digest}\n"
        
        return output

    except Exception as e:
        return f"[TOOL ERROR] An unexpected error occurred: {type(e).__name__} - {e}"
