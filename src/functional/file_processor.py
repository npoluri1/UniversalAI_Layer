import os
import re
import logging
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


class FileFormat(Enum):
    SRT = "srt"
    VTT = "vtt"
    TXT = "txt"
    JSON = "json"
    CSV = "csv"
    XML = "xml"
    HTML = "html"
    MARKDOWN = "md"
    DOCX = "docx"
    PDF = "pdf"


@dataclass
class ParsedDocument:
    format: FileFormat = FileFormat.TXT
    segments: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    raw_text: str = ""

    def get_text(self) -> str:
        return "\n".join(s.get("text", "") for s in self.segments)

    def segment_count(self) -> int:
        return len(self.segments)


class SubtitleParser:
    SRT_PATTERN = re.compile(r'(\d+)\n(\d{2}:\d{2}:\d{2}[.,]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[.,]\d{3})\n((?:.+\n?)*?)(?:\n|$)', re.MULTILINE)
    VTT_PATTERN = re.compile(r'(\d{2}:\d{2}:\d{2}[.,]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[.,]\d{3})\n((?:.+\n?)*?)(?:\n|$)', re.MULTILINE)

    def parse_srt(self, content: str) -> ParsedDocument:
        doc = ParsedDocument(format=FileFormat.SRT)
        for match in self.SRT_PATTERN.finditer(content):
            doc.segments.append({
                "index": int(match.group(1)),
                "start": match.group(2),
                "end": match.group(3),
                "text": match.group(4).strip(),
            })
        doc.raw_text = content
        return doc

    def parse_vtt(self, content: str) -> ParsedDocument:
        doc = ParsedDocument(format=FileFormat.VTT)
        content = re.sub(r'^WEBVTT.*\n', '', content, flags=re.MULTILINE)
        for match in self.VTT_PATTERN.finditer(content):
            doc.segments.append({
                "start": match.group(1),
                "end": match.group(2),
                "text": match.group(3).strip(),
            })
        doc.raw_text = content
        return doc

    def to_srt(self, segments: list) -> str:
        lines = []
        for i, seg in enumerate(segments, 1):
            lines.append(str(i))
            lines.append(f"{seg.get('start', '00:00:00,000')} --> {seg.get('end', '00:00:01,000')}")
            lines.append(seg.get("text", ""))
            lines.append("")
        return "\n".join(lines)

    def to_vtt(self, segments: list) -> str:
        lines = ["WEBVTT", ""]
        for seg in segments:
            lines.append(f"{seg.get('start', '00:00:00.000')} --> {seg.get('end', '00:00:01.000')}")
            lines.append(seg.get("text", ""))
            lines.append("")
        return "\n".join(lines)


class DocumentParser:
    def parse(self, content: str, fmt: FileFormat = FileFormat.TXT) -> ParsedDocument:
        if fmt == FileFormat.SRT:
            return SubtitleParser().parse_srt(content)
        elif fmt == FileFormat.VTT:
            return SubtitleParser().parse_vtt(content)
        elif fmt == FileFormat.JSON:
            return self._parse_json(content)
        elif fmt == FileFormat.CSV:
            return self._parse_csv(content)
        else:
            return ParsedDocument(format=fmt, segments=[{"index": 0, "text": content}], raw_text=content)

    def _parse_json(self, content: str) -> ParsedDocument:
        import json as j
        try:
            data = j.loads(content)
            if isinstance(data, list):
                segments = [{"index": i, "text": str(item)} for i, item in enumerate(data)]
            else:
                text = data.get("text", data.get("content", str(data)))
                segments = [{"index": 0, "text": text}]
            return ParsedDocument(format=FileFormat.JSON, segments=segments, raw_text=content)
        except Exception:
            return ParsedDocument(format=FileFormat.JSON, segments=[{"index": 0, "text": content}], raw_text=content)

    def _parse_csv(self, content: str) -> ParsedDocument:
        lines = content.strip().split("\n")
        segments = [{"index": i, "text": line} for i, line in enumerate(lines) if line.strip()]
        return ParsedDocument(format=FileFormat.CSV, segments=segments, raw_text=content)


class FileProcessor:
    def __init__(self):
        self.parser = DocumentParser()
        self.subtitle = SubtitleParser()

    def process(self, content: str, filename: str = "") -> ParsedDocument:
        ext = os.path.splitext(filename)[1].lower().lstrip(".") if filename else "txt"
        try:
            fmt = FileFormat(ext)
        except ValueError:
            fmt = FileFormat.TXT
        return self.parser.parse(content, fmt)

    def detect_format(self, content: str) -> FileFormat:
        if re.search(r'^\d+\n\d{2}:\d{2}:\d{2}[.,]\d{3}\s*-->', content, re.MULTILINE):
            return FileFormat.SRT
        elif content.startswith("WEBVTT"):
            return FileFormat.VTT
        return FileFormat.TXT

    def get_status(self) -> dict:
        return {"supported_formats": [f.value for f in FileFormat], "parser_ready": True}
