"""Dependency injection for repository and other shared dependencies."""
from app.config import settings
from app.repositories.base import BaseRepository
from app.repositories.memory import InMemoryRepository


# Singleton in-memory repository instance
_memory_repo: InMemoryRepository | None = None


def get_memory_repository() -> InMemoryRepository:
    """Get or create singleton in-memory repository."""
    global _memory_repo
    if _memory_repo is None:
        _memory_repo = InMemoryRepository()
    return _memory_repo


def get_repository() -> BaseRepository:
    """
    Get repository implementation based on STORAGE_BACKEND setting.
    
    Returns:
        BaseRepository: Configured repository instance
    
    Raises:
        NotImplementedError: If STORAGE_BACKEND=sql (owned by Neel, not yet wired)
        ValueError: If STORAGE_BACKEND is unknown
    """
    if settings.storage_backend == "memory":
        return get_memory_repository()
    elif settings.storage_backend == "sql":
        raise NotImplementedError(
            "SQLRepository is owned by Neel and not yet wired. "
            "Set STORAGE_BACKEND=memory in .env to use in-memory storage."
        )
    else:
        raise ValueError(f"Unknown storage backend: {settings.storage_backend}")
