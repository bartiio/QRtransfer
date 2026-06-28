import hashlib
import os
import math

CHUNK_SIZE = 600  # Default chunk size in bytes

class FileHandler:
    """
    Handles reading a file, calculating its hash, and splitting it into chunks for transfer.
    """
    def __init__(self, file_path=None):
        """
        Initializes the FileHandler with the given file path.
        Automatically calculates metadata such as file size, total chunks, and SHA-256 hash.
        """
        self.file_path = file_path
        self.file_size = 0
        self.file_name = ""
        self.total_chunks = 0
        self.file_hash = ""
        
        if self.file_path and os.path.exists(self.file_path):
            self.file_name = os.path.basename(self.file_path)
            self.file_size = os.path.getsize(self.file_path)
            self.total_chunks = math.ceil(self.file_size / CHUNK_SIZE)
            self.file_hash = self._calculate_hash(self.file_path)

    def _calculate_hash(self, path):
        sha256 = hashlib.sha256()
        with open(path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256.update(byte_block)
        return sha256.hexdigest()

    def get_metadata(self):
        return {
            "name": self.file_name,
            "size": self.file_size,
            "chunks": self.total_chunks,
            "hash": self.file_hash
        }

    def get_chunk(self, index):
        """Reads a specific chunk from the file."""
        if not self.file_path or not os.path.exists(self.file_path):
            return None
        
        with open(self.file_path, "rb") as f:
            f.seek(index * CHUNK_SIZE)
            data = f.read(CHUNK_SIZE)
            return data

class FileAssembler:
    """
    Handles receiving chunks of a file, assembling them, and verifying the final file integrity.
    """
    def __init__(self, metadata, output_dir):
        """
        Initializes the FileAssembler with metadata received from the sender.
        """
        self.metadata = metadata
        self.output_dir = output_dir
        self.chunks = {}
        self.file_name = metadata.get("name", "downloaded_file")
        self.total_chunks = metadata.get("chunks", 0)
        self.expected_hash = metadata.get("hash", "")
        
    def add_chunk(self, index, data):
        self.chunks[index] = data
        
    def is_complete(self):
        return len(self.chunks) == self.total_chunks
        
    def save_and_verify(self):
        """Saves the assembled file and verifies its hash."""
        if not self.is_complete():
            return False, "Not all chunks received"
            
        output_path = os.path.join(self.output_dir, self.file_name)
        
        # Write file
        with open(output_path, "wb") as f:
            for i in range(self.total_chunks):
                f.write(self.chunks[i])
                
        # Verify hash
        sha256 = hashlib.sha256()
        with open(output_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256.update(byte_block)
                
        calculated_hash = sha256.hexdigest()
        
        if calculated_hash == self.expected_hash:
            return True, output_path
        else:
            return False, "Hash mismatch"
