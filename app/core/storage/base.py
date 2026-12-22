from abc import ABC, abstractmethod

# Abstract Base Class. It defines a contract that storage implementations must follow.
class StorageInterface(ABC):

    @abstractmethod
    def save_file(self, storage_key: str, content: bytes) -> None:
        pass

    @abstractmethod
    def get_file(self, storage_key: str) -> bytes:
        pass

    @abstractmethod
    def delete_file(self, storage_key: str) -> None:
        pass
