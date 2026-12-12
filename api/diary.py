from dataclasses import dataclass

from fastapi import APIRouter

router = APIRouter()


@dataclass(frozen=True)
class StoredMemory:
    memory: dict
    version: int


class VersionConflict(Exception):
    def __init__(self, current: StoredMemory | None):
        super().__init__("the memory changed")
        self.current = current


def current_diary() -> int:
    raise NotImplementedError


def list_memories(diary_id: int) -> list[StoredMemory]:
    raise NotImplementedError


def get_memory(diary_id: int, memory_id: str) -> StoredMemory | None:
    raise NotImplementedError


def put_memory(diary_id: int, memory: dict, base_version: int | None) -> StoredMemory:
    raise NotImplementedError


def delete_memory(diary_id: int, memory_id: str, base_version: int | None = None) -> None:
    raise NotImplementedError


def delete_file(diary_id: int, file_id: str) -> None:
    raise NotImplementedError
