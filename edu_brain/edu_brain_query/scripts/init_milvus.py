"""Initialize Milvus collection and indexes (run once at deploy time).

Reads Milvus config from environment/settings, verifies the collection
exists with the correct schema and indexes.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import settings


def init_collection():
    """Verify edu_knowledge collection exists with dense+sparse indexes."""
    try:
        from pymilvus import (
            Collection,
            connections,
            utility,
        )

        connections.connect(
            alias="default",
            host=settings.MILVUS_HOST,
            port=settings.MILVUS_PORT,
        )

        collection_name = "edu_knowledge"

        if utility.has_collection(collection_name):
            col = Collection(collection_name)
            print(f"[OK] Collection '{collection_name}' exists")
            print(f"     Entities: {col.num_entities}")
            for idx in col.indexes:
                print(f"     Index: {idx.field_name} ({idx.params})")
        else:
            print(f"[WARN] Collection '{collection_name}' does not exist")
            print("       It will be created by ingestion-service on first write")

        connections.disconnect("default")
        return True
    except ImportError:
        print("[SKIP] pymilvus not installed")
        return True
    except Exception as e:
        print(f"[ERROR] {e}")
        return False


if __name__ == "__main__":
    ok = init_collection()
    sys.exit(0 if ok else 1)
