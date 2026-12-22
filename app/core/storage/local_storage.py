from pathlib import Path
from app.core.storage.base import StorageInterface


class LocalStorage(StorageInterface):

    def __init__(self, storage_dir: str = "storage/documents"):
        self.storage_dir = Path(storage_dir).resolve()
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def _get_file_path(self, storage_key: str) -> Path:
        file_path = (self.storage_dir / storage_key).resolve()

        # Prevent directory traversal attacks.
        if not file_path.is_relative_to(self.storage_dir):
            raise ValueError("Invalid storage key")

        return file_path

    def save_file(self, storage_key: str, content: bytes) -> None:
        file_path = self._get_file_path(storage_key)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_bytes(content)

    def get_file(self, storage_key: str) -> bytes:
        file_path = self._get_file_path(storage_key)

        if not file_path.is_file():
            raise FileNotFoundError("Document not found in storage")

        return file_path.read_bytes()

    def delete_file(self, storage_key: str) -> None:
        file_path = self._get_file_path(storage_key)

        if file_path.is_file():
            file_path.unlink()
