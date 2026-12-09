import atexit
import threading
from pathlib import Path

from qdrant_client import QdrantClient


_LOCAL_CLIENTS = {}
_LOCAL_CLIENTS_LOCK = threading.Lock()


def get_local_qdrant_client(path):
    resolved_path = str(Path(path).resolve())

    with _LOCAL_CLIENTS_LOCK:
        client = _LOCAL_CLIENTS.get(resolved_path)

        if client is None:
            client = QdrantClient(path=resolved_path)
            _LOCAL_CLIENTS[resolved_path] = client

        return client


def close_local_qdrant_clients():
    with _LOCAL_CLIENTS_LOCK:
        clients = list(_LOCAL_CLIENTS.values())
        _LOCAL_CLIENTS.clear()

    for client in clients:
        client.close()


atexit.register(close_local_qdrant_clients)
