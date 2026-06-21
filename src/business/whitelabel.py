import time
import uuid
import logging
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class BrandProfile:
    brand_id: str = field(default_factory=lambda: f"brand-{uuid.uuid4().hex[:6]}")
    company_name: str = ""
    logo_url: str = ""
    primary_color: str = "#1a73e8"
    secondary_color: str = "#0f172a"
    font_family: str = "Inter, sans-serif"
    custom_css: str = ""
    favicon_url: str = ""
    custom_domain: Optional[str] = None
    support_email: str = ""
    support_url: str = ""
    terms_url: str = ""
    privacy_url: str = ""
    custom_footer: str = ""

    def theme_config(self) -> dict:
        return {
            "primary": self.primary_color,
            "secondary": self.secondary_color,
            "font": self.font_family,
            "logo": self.logo_url,
            "favicon": self.favicon_url,
            "custom_css": bool(self.custom_css),
        }


@dataclass
class CustomDomain:
    domain: str = ""
    verified: bool = False
    ssl_enabled: bool = False
    configured_at: Optional[float] = None
    dns_records: dict = field(default_factory=lambda: {
        "CNAME": {"host": "www", "value": "universal-ai.pages.dev", "status": "pending"},
        "TXT": {"host": "@", "value": "universal-ai-verification", "status": "pending"},
    })

    def verify(self) -> bool:
        self.verified = True
        self.configured_at = time.time()
        self.ssl_enabled = True
        for record in self.dns_records.values():
            record["status"] = "verified"
        return True


class WhiteLabelEngine:
    def __init__(self):
        self.brands: dict[str, BrandProfile] = {}
        self.domains: dict[str, CustomDomain] = {}

    def create_brand(self, company_name: str, primary_color: str = "#1a73e8", logo_url: str = "") -> BrandProfile:
        brand = BrandProfile(company_name=company_name, primary_color=primary_color, logo_url=logo_url)
        self.brands[brand.brand_id] = brand
        logger.info(f"Brand profile created: {company_name}")
        return brand

    def configure_domain(self, brand_id: str, domain: str) -> Optional[CustomDomain]:
        brand = self.brands.get(brand_id)
        if not brand:
            return None
        cd = CustomDomain(domain=domain)
        self.domains[brand_id] = cd
        brand.custom_domain = domain
        return cd

    def verify_domain(self, brand_id: str) -> bool:
        cd = self.domains.get(brand_id)
        if cd:
            return cd.verify()
        return False

    def apply_theme(self, brand_id: str, target_html: str) -> str:
        brand = self.brands.get(brand_id)
        if not brand:
            return target_html
        theme = brand.theme_config()
        return target_html.replace("{{PRIMARY_COLOR}}", theme["primary"]).replace("{{SECONDARY_COLOR}}", theme["secondary"])

    def get_status(self) -> dict:
        return {"brands": len(self.brands), "domains_configured": len(self.domains), "domains_verified": sum(1 for d in self.domains.values() if d.verified)}
