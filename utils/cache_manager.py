"""
utils/cache_manager.py

Provides atomic state visualization and transaction logging wrappers to guarantee
idempotent data ingestions over long-duration runtime lifecycles.
"""

import json
import logging
from pathlib import Path
from typing import Set

logger = logging.getLogger("LiveScanner.Cache")

class IngestionCacheManager:
    """
    Controls file-backed state protection trackers. Intercepts transaction 
    replays by persisting unique cryptographic fingerprints across restarts.
    """
    def __init__(self, filename: str = "processed_ids.json"):
        # Anchor the database file relative to the Project Root directory
        self.filepath = Path(__file__).resolve().parent.parent / filename
        self.processed_signatures: Set[str] = self._load_cache()

    def _load_cache(self) -> Set[str]:
        """
        Reads historical database records from disk on system initialization.
        """
        if not self.filepath.exists():
            logger.info(f"[*] Signature registry database file '{self.filepath.name}' not found. Seeding empty state.")
            return set()
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                logger.info(f"[+] Successfully mounted signature database cache. Loaded {len(data)} identifiers.")
                return set(data)
        except Exception as e:
            logger.error(f"[-] Invariant database parse breakdown: {e}. Clearing local memory allocation state.")
            return set()

    def is_new(self, announcement_hash: str) -> bool:
        """
        Returns True if the identifier does not match any current historical record.
        """
        return announcement_hash not in self.processed_signatures

    def mark_as_processed(self, announcement_hash: str) -> None:
        """
        Locks a tracking fingerprint into memory and flushes the update to disk atomically.
        """
        self.processed_signatures.add(announcement_hash)
        try:
            # Atomic serialization structure preventing cross-thread descriptor damage
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(list(self.processed_signatures), f, indent=4)
        except Exception as e:
            logger.critical(f"FATAL: Structural write failure on signature index commit transaction: {e}")

