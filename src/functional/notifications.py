import time
import uuid
import json
import logging
from dataclasses import dataclass, field
from typing import Optional, Callable

logger = logging.getLogger(__name__)


@dataclass
class Notification:
    notification_id: str = field(default_factory=lambda: f"notif-{uuid.uuid4().hex[:8]}")
    channel: str = ""
    recipient: str = ""
    subject: str = ""
    body: str = ""
    priority: str = "normal"
    status: str = "pending"
    sent_at: Optional[float] = None
    error: str = ""
    metadata: dict = field(default_factory=dict)

    def mark_sent(self):
        self.status = "sent"
        self.sent_at = time.time()

    def mark_failed(self, error: str):
        self.status = "failed"
        self.error = error


class EmailNotifier:
    def __init__(self):
        self.sent: list = []

    def send(self, to: str, subject: str, body: str) -> Notification:
        notif = Notification(channel="email", recipient=to, subject=subject, body=body)
        success = "@" in to and "." in to.split("@")[-1]
        if success:
            notif.mark_sent()
        else:
            notif.mark_failed("invalid_email")
        self.sent.append(notif)
        return notif


class WebhookNotifier:
    def __init__(self):
        self.webhooks: dict[str, str] = {}
        self.calls: list = []

    def register(self, url: str, secret: str = "") -> str:
        hook_id = f"wh-{uuid.uuid4().hex[:8]}"
        self.webhooks[hook_id] = url
        return hook_id

    def unregister(self, hook_id: str):
        self.webhooks.pop(hook_id, None)

    def send(self, event: str, payload: dict) -> list[Notification]:
        results = []
        for hook_id, url in self.webhooks.items():
            notif = Notification(channel="webhook", recipient=url, subject=event, body=json.dumps(payload))
            if url.startswith("http"):
                notif.mark_sent()
            else:
                notif.mark_failed("invalid_url")
            self.calls.append({"hook_id": hook_id, "url": url, "event": event, "status": notif.status})
            results.append(notif)
        return results


class SlackNotifier:
    def __init__(self, webhook_url: str = ""):
        self.webhook_url = webhook_url
        self.messages: list = []

    def send(self, channel: str, text: str, blocks: list = None) -> Notification:
        notif = Notification(channel=f"slack:{channel}", recipient=channel, subject="", body=text, metadata={"blocks": blocks or []})
        if self.webhook_url:
            notif.mark_sent()
        else:
            notif.mark_failed("no_webhook_configured")
        self.messages.append(notif)
        return notif


class TeamsNotifier:
    def __init__(self, webhook_url: str = ""):
        self.webhook_url = webhook_url
        self.messages: list = []

    def send(self, title: str, text: str, theme_color: str = "0078D7") -> Notification:
        notif = Notification(channel="teams", recipient="microsoft_teams", subject=title, body=text, metadata={"theme_color": theme_color})
        if self.webhook_url:
            notif.mark_sent()
        else:
            notif.mark_failed("no_webhook_configured")
        self.messages.append(notif)
        return notif


class PagerDutyNotifier:
    def __init__(self, routing_key: str = ""):
        self.routing_key = routing_key
        self.alerts: list = []

    def trigger(self, summary: str, severity: str = "critical", source: str = "universal-ai") -> Notification:
        notif = Notification(channel="pagerduty", recipient="pagerduty", subject=f"[{severity}] {summary}", body=summary, priority="high")
        if self.routing_key:
            notif.mark_sent()
        else:
            notif.mark_failed("no_routing_key")
        self.alerts.append(notif)
        return notif


class NotificationEngine:
    def __init__(self):
        self.email = EmailNotifier()
        self.webhook = WebhookNotifier()
        self.slack = SlackNotifier()
        self.teams = TeamsNotifier()
        self.pagerduty = PagerDutyNotifier()
        self.history: list = []

    def notify_all(self, subject: str, body: str, channels: list[str] = None) -> list[Notification]:
        channels = channels or ["email", "slack", "teams"]
        results = []
        if "email" in channels:
            results.append(self.email.send("admin@universal-ai.com", subject, body))
        if "slack" in channels:
            results.append(self.slack.send("#alerts", body))
        if "teams" in channels:
            results.append(self.teams.send(subject, body))
        if "webhook" in channels:
            results.extend(self.webhook.send(subject, {"subject": subject, "body": body}))
        if "pagerduty" in channels:
            results.append(self.pagerduty.trigger(subject))
        self.history.extend(results)
        return results

    def get_status(self) -> dict:
        return {
            "total_sent": len(self.history),
            "email_sent": len(self.email.sent),
            "webhooks_registered": len(self.webhook.webhooks),
            "slack_messages": len(self.slack.messages),
            "teams_messages": len(self.teams.messages),
            "pagerduty_alerts": len(self.pagerduty.alerts),
        }
