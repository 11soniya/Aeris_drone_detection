import asyncio
import json

class ConnectionManager:
    """One queued snapshot per client: slow browsers never stall inference."""
    def __init__(self):
        self.clients = set()

    def subscribe(self):
        queue = asyncio.Queue(maxsize=1)
        self.clients.add(queue)
        return queue

    def unsubscribe(self, queue):
        self.clients.discard(queue)

    def publish(self, snapshot):
        encoded = json.dumps(snapshot, allow_nan=False)
        for queue in tuple(self.clients):
            if queue.full():
                queue.get_nowait()
            queue.put_nowait(encoded)

