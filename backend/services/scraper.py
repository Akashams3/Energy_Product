"""
services/scraper.py — Amazon product scraper for WattWise AI.

Enhanced 3-tier fallback system:
  1. Direct HTML scraping with BeautifulSoup
  2. Category-based estimation using user-provided category + URL text
  3. LLM-based extraction via Groq (sends any scraped text to LLM for intelligent parsing)

NOTE: Amazon actively blocks scrapers. This implementation uses:
  - Rotating user agents
  - Session cookies with realistic headers
  - Randomized headers
  - Delay between requests
  - Exponential backoff retry (up to 3 attempts)
  For production, consider a paid proxy/scraping API (ScraperAPI, Zyte, etc.)
"""

import os
import re
import json
import time
import random
import logging
from typing import Optional, Dict, Any
import requests
from bs4 import BeautifulSoup

from services.fallback_db import detect_category, estimate_watts_from_text

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────
#  USER-AGENT POOL (Rotate to reduce bot detection)
# ─────────────────────────────────────────────────────────────

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4.1 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36 Edg/123.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
]


def get_request_headers() -> Dict[str, str]:
    """Returns randomized HTTP headers to mimic a real browser."""
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Cache-Control": "max-age=0",
        "DNT": "1",
    }


def normalize_amazon_url(url: str) -> str:
    """
    Normalizes an Amazon product URL to a clean ASIN-based URL.
    Handles various Amazon URL formats (short URLs, /dp/, /gp/product/, etc.)
    Works for amazon.in, amazon.com, amzn.in, amzn.to, etc.
    """
    # Extract ASIN from URL
    asin_patterns = [
        r"/dp/([A-Z0-9]{10})",
        r"/gp/product/([A-Z0-9]{10})",
        r"/product/([A-Z0-9]{10})",
        r"/ASIN/([A-Z0-9]{10})",
        r"asin=([A-Z0-9]{10})",
    ]

    # Detect base domain
    if "amazon.in" in url or "amzn.in" in url:
        base = "https://www.amazon.in/dp/"
    elif "amazon.com" in url or "amzn.com" in url:
        base = "https://www.amazon.com/dp/"
    else:
        base = "https://www.amazon.in/dp/"

    for pattern in asin_patterns:
        match = re.search(pattern, url, re.IGNORECASE)
        if match:
            return f"{base}{match.group(1)}"

    return url  # Return as-is if ASIN not found


def extract_product_text(soup: BeautifulSoup) -> Dict[str, str]:
    """
    Extracts key text fields from an Amazon product page's parsed HTML.
    Returns a dict with: title, description, feature_bullets, tech_specs
    """
    result = {}

    # ── Product Title ────────────────────────────────────────
    title_selectors = [
        ("span", {"id": "productTitle"}),
        ("span", {"id": "title"}),
        ("h1", {"class": "a-size-large"}),
        ("h1", {}),
    ]
    for tag, attrs in title_selectors:
        el = soup.find(tag, attrs)
        if el and el.get_text(strip=True):
            result["title"] = el.get_text(strip=True)
            break

    # ── Feature Bullets ──────────────────────────────────────
    bullets_div = soup.find("div", {"id": "feature-bullets"})
    if bullets_div:
        bullets = [li.get_text(strip=True) for li in bullets_div.find_all("li")]
        result["feature_bullets"] = " | ".join(bullets)

    # ── Product Description ──────────────────────────────────
    desc_div = soup.find("div", {"id": "productDescription"})
    if desc_div:
        result["description"] = desc_div.get_text(strip=True)[:1000]

    # ── Technical Specifications Table ───────────────────────
    tech_specs = {}
    spec_table_selectors = [
        {"id": "productDetails_techSpec_section_1"},
        {"id": "productDetails_db_sections"},
        {"id": "technicalSpecifications_section_1"},
        {"class": "a-keyvalue prodDetTable"},
        {"id": "productDetails_detailBullets_sections1"},
    ]
    for sel in spec_table_selectors:
        table = soup.find("table", sel) or soup.find("div", sel)
        if table:
            for row in table.find_all("tr"):
                cells = row.find_all(["th", "td"])
                if len(cells) == 2:
                    key = cells[0].get_text(strip=True).lower()
                    val = cells[1].get_text(strip=True)
                    tech_specs[key] = val

    # Also try detail bullets
    detail_bullets = soup.find("div", {"id": "detailBullets_feature_div"})
    if detail_bullets:
        for item in detail_bullets.find_all("li"):
            spans = item.find_all("span")
            if len(spans) >= 2:
                key = spans[0].get_text(strip=True).lower().replace(":", "").strip()
                val = spans[1].get_text(strip=True)
                if key and val:
                    tech_specs[key] = val

    result["tech_specs"] = tech_specs

    # ── A+ Content / Additional Info ─────────────────────────
    aplus = soup.find("div", {"id": "aplus"})
    if aplus:
        result["aplus_content"] = aplus.get_text(separator=" ", strip=True)[:1000]

    return result


def extract_wattage_from_specs(tech_specs: Dict[str, str]) -> Optional[float]:
    """
    Looks for wattage in the technical specifications dictionary.
    Checks common spec key names used across appliance categories.
    """
    watt_keys = [
        "wattage", "power consumption", "rated power", "power input",
        "rated wattage", "maximum power", "energy consumption",
        "power (watts)", "total power", "input power",
        "power rating", "rated voltage and power", "power",
        "maximum wattage", "cooling capacity",
    ]

    for key, val in tech_specs.items():
        key_lower = key.lower()
        # Check if this key is a wattage-related key
        for wk in watt_keys:
            if wk in key_lower:
                # Extract number from value like "1500 Watts" or "1.5 kW"
                kw_match = re.search(r"(\d+(?:\.\d+)?)\s*k[wW]", val)
                if kw_match:
                    return float(kw_match.group(1)) * 1000

                w_match = re.search(r"(\d+(?:\.\d+)?)\s*[wW]", val)
                if w_match:
                    watts = float(w_match.group(1))
                    if 1 <= watts <= 20000:
                        return watts

    return None


def extract_energy_rating(tech_specs: Dict[str, str], full_text: str) -> Optional[str]:
    """Extracts energy star rating from specs or full text."""
    for key, val in tech_specs.items():
        if "star" in key.lower() or "energy" in key.lower() and "rating" in key.lower():
            star_match = re.search(r"(\d+(?:\.\d+)?)\s*star", val, re.IGNORECASE)
            if star_match:
                return f"{star_match.group(1)} Star"

    # Try from full text
    star_match = re.search(r"(\d+(?:\.\d+)?)\s*star\s*(?:rated|rating|bee)", full_text, re.IGNORECASE)
    if star_match:
        return f"{star_match.group(1)} Star"

    return None


def extract_brand(tech_specs: Dict[str, str], title: str) -> Optional[str]:
    """Extracts brand from tech specs or product title."""
    for key, val in tech_specs.items():
        if "brand" in key.lower() or "manufacturer" in key.lower():
            return val.strip()

    # Try first word of title (often the brand)
    first_word = title.split()[0] if title else None
    if first_word and len(first_word) > 2 and first_word.isalpha():
        return first_word

    return None


# ─────────────────────────────────────────────────────────────
#  TIER 3: LLM-BASED EXTRACTION (via Groq)
# ─────────────────────────────────────────────────────────────

def llm_extract_appliance_data(text: str, user_category: Optional[str] = None) -> Dict[str, Any]:
    """
    Uses Groq LLM to extract appliance details from raw text.
    This is the last-resort fallback when HTML scraping fails but we got some text.
    """
    try:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key or api_key == "dummy":
            return {}

        from langchain_groq import ChatGroq
        from langchain_core.messages import SystemMessage, HumanMessage

        llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            groq_api_key=api_key,
            model_kwargs={"response_format": {"type": "json_object"}}
        )

        prompt = f"""You are an appliance data extractor. Given product text from an Amazon page, extract:
- name: A short display name (max 80 chars)
- category: The appliance type (AC, Fan, Fridge, TV, Washing Machine, Microwave, Water Heater, Iron, LED Light, Laptop, etc.)
- brand: The brand name
- power_watts: The power consumption in Watts (be accurate, use industry standards if not explicitly stated)
- energy_rating: Energy star rating if mentioned (e.g., "5 Star")

{"User specified category: " + user_category if user_category else "Detect the category automatically."}

Return ONLY valid JSON:
{{"name": "...", "category": "...", "brand": "...", "power_watts": <number>, "energy_rating": "..." or null}}

Product Text:
{text[:3000]}"""

        response = llm.invoke([
            SystemMessage(content="You are a precise data extraction AI. Extract appliance specifications from product text. Always return valid JSON."),
            HumanMessage(content=prompt)
        ])

        result = json.loads(response.content)
        logger.info(f"LLM extraction successful: {result.get('name', 'Unknown')}")
        return result

    except Exception as e:
        logger.warning(f"LLM extraction failed: {e}")
        return {}


# ─────────────────────────────────────────────────────────────
#  MAIN SCRAPING FUNCTION (3-Tier Fallback)
# ─────────────────────────────────────────────────────────────

def scrape_amazon_product(url: str, user_category: Optional[str] = None) -> Dict[str, Any]:
    """
    Main scraping function with 3-tier fallback system.

    Tier 1: Direct HTML scraping from Amazon page
    Tier 2: Category-based estimation from user input + URL text
    Tier 3: LLM-based extraction from any scraped text

    Args:
        url: Amazon product URL
        user_category: Category provided by the user (optional, improves accuracy)

    Returns:
        dict with keys:
            - success (bool)
            - name, category, brand, power_watts, energy_rating
            - source ('scraped' | 'estimated' | 'llm_extracted' | 'failed')
            - confidence (float)
            - error (str, if failed)
    """
    result = {
        "success": False,
        "name": None,
        "category": None,
        "brand": None,
        "power_watts": None,
        "energy_rating": None,
        "source": "failed",
        "confidence": 0.0,
        "error": None,
    }

    scraped_text = ""
    title = ""
    tech_specs = {}

    try:
        # Normalize URL
        clean_url = normalize_amazon_url(url)
        logger.info(f"Scraping URL: {clean_url}")

        # ── TIER 1: Direct HTML Scraping (with retry) ────────
        max_retries = 3
        response = None

        for attempt in range(max_retries):
            try:
                time.sleep(random.uniform(1.0, 2.5) * (attempt + 1))  # Exponential backoff

                session = requests.Session()
                # First visit Amazon homepage to get cookies
                if attempt == 0:
                    try:
                        session.get(
                            "https://www.amazon.in",
                            headers=get_request_headers(),
                            timeout=10,
                        )
                    except Exception:
                        pass

                response = session.get(
                    clean_url,
                    headers=get_request_headers(),
                    timeout=15,
                    allow_redirects=True,
                )

                if response.status_code == 200:
                    # Check for CAPTCHA
                    if "Enter the characters you see below" in response.text or "robot" in response.text.lower()[:500]:
                        logger.warning(f"CAPTCHA on attempt {attempt + 1}")
                        if attempt < max_retries - 1:
                            continue
                    else:
                        break  # Success
                elif response.status_code == 503:
                    logger.warning(f"503 on attempt {attempt + 1}")
                    if attempt < max_retries - 1:
                        continue

            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as e:
                logger.warning(f"Request error attempt {attempt + 1}: {e}")
                if attempt < max_retries - 1:
                    continue

        # Parse whatever we got
        if response and response.status_code == 200:
            soup = BeautifulSoup(response.content, "lxml")
            product_data = extract_product_text(soup)

            title = product_data.get("title", "")
            bullets = product_data.get("feature_bullets", "")
            description = product_data.get("description", "")
            tech_specs = product_data.get("tech_specs", {})
            aplus = product_data.get("aplus_content", "")

            scraped_text = f"{title} {bullets} {description} {aplus}"

            if title:
                # We got a title — try to extract everything
                category = user_category or detect_category(scraped_text) or "Other"
                brand = extract_brand(tech_specs, title)
                energy_rating = extract_energy_rating(tech_specs, scraped_text)

                # Try specs table first for wattage
                power_watts = extract_wattage_from_specs(tech_specs)
                confidence = 0.95
                source = "scraped"

                # If not found in specs, try text extraction
                if power_watts is None:
                    power_watts, confidence, method = estimate_watts_from_text(scraped_text, category)
                    source = "estimated" if method in ("rule_based", "default") else "scraped"

                # Clean up title for display name
                name = title[:200] if title else "Unknown Appliance"
                if len(name) > 80:
                    name = name[:80].rsplit(" ", 1)[0] + "..."

                result.update({
                    "success": True,
                    "name": name,
                    "category": category,
                    "brand": brand,
                    "power_watts": round(power_watts, 1),
                    "energy_rating": energy_rating,
                    "source": source,
                    "confidence": round(confidence, 2),
                    "raw_title": title,
                })
                return result

        # ── TIER 2: User category + URL text estimation ──────
        if user_category:
            logger.info(f"Tier 2: Using user category '{user_category}' for estimation")
            url_text = url.replace("-", " ").replace("/", " ").replace("_", " ")
            combined_text = f"{url_text} {scraped_text}"
            watts, confidence, method = estimate_watts_from_text(combined_text, user_category)

            result.update({
                "success": True,
                "name": f"{user_category} (from Amazon link)",
                "category": user_category,
                "brand": None,
                "power_watts": round(watts, 1),
                "energy_rating": None,
                "source": "estimated",
                "confidence": round(confidence, 2),
            })
            return result

        # ── TIER 3: LLM-based extraction ─────────────────────
        if scraped_text.strip():
            logger.info("Tier 3: Attempting LLM-based extraction")
            llm_data = llm_extract_appliance_data(scraped_text, user_category)

            if llm_data and llm_data.get("power_watts"):
                result.update({
                    "success": True,
                    "name": llm_data.get("name", "Unknown Appliance")[:80],
                    "category": llm_data.get("category", user_category or "Other"),
                    "brand": llm_data.get("brand"),
                    "power_watts": round(float(llm_data["power_watts"]), 1),
                    "energy_rating": llm_data.get("energy_rating"),
                    "source": "llm_extracted",
                    "confidence": 0.75,
                })
                return result

        # ── FINAL FALLBACK: URL text only ────────────────────
        url_text = url.replace("-", " ").replace("/", " ").replace("_", " ")
        category = user_category or detect_category(url_text) or "Other"
        watts, confidence, method = estimate_watts_from_text(url_text, category)

        result.update({
            "success": True,
            "name": f"(Estimated) {category}",
            "category": category,
            "power_watts": round(watts, 1),
            "source": "estimated",
            "confidence": round(confidence, 2),
            "error": "Could not scrape Amazon page. Using category-based estimation.",
        })
        return result

    except Exception as e:
        logger.exception(f"Scraping error for URL: {url}")
        # Even on total failure, try estimation if we have a category
        if user_category:
            watts, conf, _ = estimate_watts_from_text("", user_category)
            result.update({
                "success": True,
                "name": f"(Estimated) {user_category}",
                "category": user_category,
                "power_watts": round(watts, 1),
                "source": "estimated",
                "confidence": round(conf, 2),
                "error": f"Scraping failed: {str(e)}. Using estimation.",
            })
        else:
            result["error"] = f"Unexpected error: {str(e)}"

    return result
