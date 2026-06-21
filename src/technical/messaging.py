import time
import uuid
import json
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional, Callable

logger = logging.getLogger(__name__)


class MessagePriority(Enum):
    LOW = 0
    NORMAL = 1
    HIGH = 2
    CRITICAL = 3


@dataclass
class Message:
    message_id: str = field(default_factory=lambda: f"msg-{uuid.uuid4().hex[:12]}")
    topic: str = ""
    payload: dict = field(default_factory=dict)
    priority: MessagePriority = MessagePriority.NORMAL
    headers: dict = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)
    ttl_seconds: int = 3600

    def to_dict(self) -> dict:
        return {"message_id": self.message_id, "topic": self.topic, "payload": self.payload, "priority": self.priority.value, "headers": self.headers, "timestamp": self.timestamp}


@dataclass
class Subscription:
    subscription_id: str = ""
    topic: str = ""
    callback: Optional[Callable] = None
    queue_name: str = ""


class MessageQueue:
    def __init__(self, name: str = "default"):
        self.name = name
        self.queues: dict[str, list[Message]] = {}

    def publish(self, topic: str, message: Message):
        if topic not in self.queues:
            self.queues[topic] = []
        self.queues[topic].append(message)
        logger.debug(f"Message published to {topic}: {message.message_id}")

    def consume(self, topic: str, batch_size: int = 10) -> list[Message]:
        messages = self.queues.get(topic, [])
        batch = messages[:batch_size]
        self.queues[topic] = messages[batch_size:]
        return batch

    def acknowledge(self, message_id: str):
        pass

    def queue_depth(self, topic: str) -> int:
        return len(self.queues.get(topic, []))

    def get_status(self) -> dict:
        return {topic: len(msgs) for topic, msgs in self.queues.items()}


class SolaceClient:
    def __init__(self, host: str = "localhost", vpn: str = "default", username: str = "admin"):
        self.host = host
        self.vpn = vpn
        self.username = username
        self.connected = False
        self.topics: dict[str, Any] = {}

    def connect(self) -> bool:
        self.connected = True
        logger.info(f"Solace connected: {self.host}/{self.vpn}")
        return True

    def publish(self, topic: str, payload: dict, dmq: bool = True):
        self.topics.setdefault(topic, []).append({"payload": payload, "dmq_enabled": dmq, "published_at": time.time()})

    def subscribe(self, topic: str, callback: Optional[Callable] = None):
        self.topics.setdefault(topic, [])

    def get_status(self) -> dict:
        return {"connected": self.connected, "host": self.host, "vpn": self.vpn, "topics": len(self.topics)}


class RabbitMQClient:
    def __init__(self, host: str = "localhost", queue: str = "translations"):
        self.host = host
        self.queue = queue
        self.connected = False
        self.messages: list = []

    def connect(self) -> bool:
        self.connected = True
        return True

    def publish(self, routing_key: str, body: dict):
        self.messages.append({"routing_key": routing_key, "body": body, "published_at": time.time()})

    def consume(self, queue: str = "") -> list:
        q = queue or self.queue
        return [m for m in self.messages if m["routing_key"] == q]

    def get_status(self) -> dict:
        return {"connected": self.connected, "host": self.host, "queue": self.queue, "messages_published": len(self.messages)}


class KafkaClient:
    def __init__(self, bootstrap_servers: str = "localhost:9092"):
        self.bootstrap_servers = bootstrap_servers
        self.connected = False
        self.topics: dict[str, list] = {}

    def connect(self) -> bool:
        self.connected = True
        return True

    def produce(self, topic: str, key: str = "", value: dict = None):
        self.topics.setdefault(topic, []).append({"key": key, "value": value or {}, "timestamp": time.time()})

    def consume(self, topic: str, group_id: str = "default") -> list:
        return self.topics.get(topic, [])

    def get_status(self) -> dict:
        return {"connected": self.connected, "brokers": self.bootstrap_servers, "topics": len(self.topics)}


class EventBus:
    def __init__(self):
        self.subscribers: dict[str, list[Callable]] = {}
        self.history: list[Message] = []
        self.max_history = 100

    def subscribe(self, event_type: str, callback: Callable):
        self.subscribers.setdefault(event_type, []).append(callback)

    def publish(self, event_type: str, payload: dict, source: str = ""):
        msg = Message(topic=event_type, payload=payload, headers={"source": source})
        self.history.append(msg)
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]
        for cb in self.subscribers.get(event_type, []):
            try:
                cb(msg)
            except Exception as e:
                logger.error(f"EventBus callback error: {e}")

    def get_status(self) -> dict:
        return {"subscribers": {k: len(v) for k, v in self.subscribers.items()}, "history_size": len(self.history)}


class MessageBroker:
    def __init__(self):
        self.queue = MessageQueue()
        self.solace = SolaceClient()
        self.rabbitmq = RabbitMQClient()
        self.kafka = KafkaClient()
        self.event_bus = EventBus()
        self.solace_topics: dict = {}

    def publish(self, topic: str, payload: dict):
        self.queue.publish(topic, Message(topic=topic, payload=payload))
        self.solace.publish(topic, payload)
        self.rabbitmq.publish(topic, payload)
        self.kafka.produce(topic, value=payload)
        self.event_bus.publish(topic, payload, source="MessageBroker")

    def get_status(self) -> dict:
        return {
            "queue": self.queue.get_status(),
            "solace": self.solace.get_status(),
            "rabbitmq": self.rabbitmq.get_status(),
            "kafka": self.kafka.get_status(),
            "event_bus": self.event_bus.get_status(),
        }
