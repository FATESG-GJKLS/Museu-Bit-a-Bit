"""Barramento reativo de eventos (Pub/Sub Stream) para consumidores em tempo real (SSE)."""

from collections.abc import Iterator
from contextlib import contextmanager
import queue
import threading


class EventBus:
    """Stream reativo thread-safe que transmite eventos de interação a múltiplos assinantes."""

    def __init__(self, max_buffer: int = 128):
        self._lock = threading.Lock()
        self._subscribers: set[queue.Queue] = set()
        self._max_buffer = max_buffer

    @contextmanager
    def subscribe(self) -> Iterator[queue.Queue]:
        """Registra um assinante temporário no stream e remove automaticamente ao sair."""
        subscriber: queue.Queue = queue.Queue(maxsize=self._max_buffer)
        with self._lock:
            self._subscribers.add(subscriber)
        try:
            yield subscriber
        finally:
            with self._lock:
                self._subscribers.discard(subscriber)

    def publish(self, event: dict) -> None:
        """Publica um evento imutável para todos os assinantes ativos sem bloquear."""
        with self._lock:
            targets = tuple(self._subscribers)
        for subscriber in targets:
            try:
                subscriber.put_nowait(event)
            except queue.Full:
                try:
                    subscriber.get_nowait()
                    subscriber.put_nowait(event)
                except queue.Empty:
                    pass

    @property
    def subscriber_count(self) -> int:
        with self._lock:
            return len(self._subscribers)
