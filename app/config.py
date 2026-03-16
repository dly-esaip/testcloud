import os

class Config:
    CACHE_TTL = int(os.getenv("CACHE_TTL", 60))
    BLOB_CONTAINER = os.getenv("AZURE_BLOB_CONTAINER_NAME", "content")
    AZURE_CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING", "")
