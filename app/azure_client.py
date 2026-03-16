import json
import yaml
from azure.storage.blob import BlobServiceClient

class AzureContentLoader:
    def __init__(self, connection_string, container):
        if not connection_string:
            self.client = None
            return

        self.client = BlobServiceClient.from_connection_string(connection_string)
        self.container = self.client.get_container_client(container)

    def load(self, blob_name):
        if not self.client:
            raise RuntimeError("Azure Blob Storage non configuré")

        blob = self.container.get_blob_client(blob_name)
        content = blob.download_blob().readall().decode("utf-8")

        if blob_name.endswith(".json"):
            return json.loads(content)
        if blob_name.endswith(".yaml") or blob_name.endswith(".yml"):
            return yaml.safe_load(content)

        raise ValueError("Format non supporté")
