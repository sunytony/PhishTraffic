"""Extract the 21 HTML-content features used by PhishTraffic."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
from urllib.parse import urljoin, urlparse

import pandas as pd
from bs4 import BeautifulSoup, Comment

from feature_schema import CONTENT_FEATURES


def second_level_label(url: str) -> str:
    parts = (urlparse(url).hostname or "").lower().split(".")
    return parts[-2] if len(parts) >= 2 else ""


def internal_external_links(
    soup: BeautifulSoup, page_url: str
) -> tuple[int, int]:
    base_domain = (urlparse(page_url).netloc or "").lower()
    internal = 0
    external = 0
    for tag in soup.find_all("a", href=True):
        href = str(tag.get("href", "")).strip()
        if not href or href.startswith(("javascript:", "mailto:")):
            continue
        link_domain = urlparse(urljoin(page_url, href)).netloc.lower()
        if base_domain in link_domain:
            internal += 1
        else:
            external += 1
    return internal, external


def contains_login_form(soup: BeautifulSoup) -> int:
    keywords = ("password", "pass", "login", "signin")
    for form in soup.find_all("form"):
        for input_tag in form.find_all("input"):
            for attribute in ("type", "name", "id", "placeholder"):
                value = str(input_tag.get(attribute, "")).lower()
                if any(keyword in value for keyword in keywords):
                    return 1
    return 0


def has_alarm_window(soup: BeautifulSoup) -> int:
    keywords = ("alert(", "prompt(", "confirm(")
    for script_tag in soup.find_all("script"):
        content = (script_tag.string or "").lower()
        if any(keyword in content for keyword in keywords):
            return 1
    return 0


def is_external(resource_url: str, base_domain: str) -> bool:
    parsed = urlparse(resource_url)
    return bool(parsed.netloc and base_domain not in parsed.netloc)


def resource_counts(
    soup: BeautifulSoup, page_url: str
) -> tuple[int, int]:
    base_domain = urlparse(page_url).netloc.lower()
    internal = 0
    external = 0
    for tag_name, attribute in {
        "link": "href",
        "img": "src",
        "script": "src",
    }.items():
        for element in soup.find_all(tag_name):
            resource = element.get(attribute)
            if not resource:
                continue
            if is_external(str(resource), base_domain):
                external += 1
            else:
                internal += 1
    for noscript in soup.find_all("noscript"):
        nested = BeautifulSoup(noscript.decode_contents(), "html.parser")
        for tag_name in ("img", "script"):
            for element in nested.find_all(tag_name):
                resource = element.get("src")
                if not resource:
                    continue
                if is_external(str(resource), base_domain):
                    external += 1
                else:
                    internal += 1
    return internal, external


def extract_content_features(
    html_code: str, page_url: str
) -> dict[str, int]:
    """Return one ordered HTML-content feature record."""
    if not isinstance(html_code, str):
        raise TypeError("html_code must be text")
    if not isinstance(page_url, str) or not page_url.strip():
        raise ValueError("page_url must be a non-empty string")

    soup = BeautifulSoup(html_code, "html.parser")
    internal_links, external_links = internal_external_links(soup, page_url)
    empty_links = len(
        soup.find_all("a", href=lambda value: value == "" or value == "#")
    )

    style_length = sum(
        len(tag.string or "") for tag in soup.find_all("style")
    )
    script_length = sum(
        len(tag.string or "") for tag in soup.find_all("script")
    )
    link_length = sum(len(str(tag)) for tag in soup.find_all("link"))
    comments = soup.find_all(
        string=lambda text: isinstance(text, Comment)
    )
    comment_length = sum(len(comment) for comment in comments)
    form_length = sum(len(str(tag)) for tag in soup.find_all("form"))

    hidden_divs = 0
    for div in soup.find_all("div"):
        style = str(div.get("style", "")).lower()
        if "visibility: hidden" in style or "display: none" in style:
            hidden_divs += 1

    disabled_buttons = sum(
        str(button.get("disabled", "")).lower() == "disabled"
        for button in soup.find_all("button")
    )
    special_inputs = 0
    for input_tag in soup.find_all("input"):
        if str(input_tag.get("type", "")).lower() == "hidden":
            special_inputs += 1
        if str(input_tag.get("disabled", "")).lower() == "disabled":
            special_inputs += 1
        if input_tag.get("value") is not None:
            special_inputs += 1

    url_brand = second_level_label(page_url)
    title = soup.find("title")
    brand_consistency = int(
        bool(
            url_brand
            and title
            and title.string
            and url_brand in title.string.lower()
        )
    )

    link_brands: list[str] = []
    for anchor in soup.find_all("a", href=True):
        brand = second_level_label(str(anchor.get("href", "")))
        if brand:
            link_brands.append(brand)
    if link_brands:
        most_common_brand, most_common_count = Counter(
            link_brands
        ).most_common(1)[0]
        link_brand_consistency = int(most_common_brand == url_brand)
    else:
        most_common_count = 0
        link_brand_consistency = 0

    internal_resources, external_resources = resource_counts(soup, page_url)
    brand_occurrences = (
        html_code.lower().count(url_brand.lower()) if url_brand else 0
    )

    values = {
        "Count_internal_link": internal_links,
        "Count_external_link": external_links,
        "Count_empty_links": empty_links,
        "contains_login_form": contains_login_form(soup),
        "style_length": style_length,
        "script_length": script_length,
        "link_length": link_length,
        "comment_length": comment_length,
        "form_length": form_length,
        "total_html_length": len(html_code),
        "has_alarm_window": has_alarm_window(soup),
        "has_redirect_string": int("redirect" in html_code.lower()),
        "hidden_div_count": hidden_divs,
        "disabled_button_count": disabled_buttons,
        "special_input_count": special_inputs,
        "check_brand_consistency": brand_consistency,
        "most_freq_link_brand_count": most_common_count,
        "is_link_brand_consistent": link_brand_consistency,
        "internal_resource_count": internal_resources,
        "external_resource_count": external_resources,
        "count_url_brand_occurences": brand_occurrences,
    }
    if list(values) != CONTENT_FEATURES:
        raise RuntimeError("content feature schema mismatch")
    return values


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--id-column", default="sample_id")
    parser.add_argument("--url-column", default="url")
    parser.add_argument("--html-column", default="html_path")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    manifest = pd.read_csv(args.manifest)
    required = {args.id_column, args.url_column, args.html_column}
    missing = required - set(manifest.columns)
    if missing:
        raise ValueError(f"missing manifest columns: {sorted(missing)}")

    records: list[dict[str, int]] = []
    root = args.manifest.resolve().parent
    for row in manifest.itertuples(index=False):
        values = row._asdict()
        html_path = Path(str(values[args.html_column]))
        if not html_path.is_absolute():
            html_path = root / html_path
        html_code = html_path.read_text(encoding="utf-8", errors="replace")
        records.append(
            extract_content_features(
                html_code, str(values[args.url_column])
            )
        )

    output = pd.DataFrame(records, columns=CONTENT_FEATURES)
    output.insert(0, args.id_column, manifest[args.id_column].values)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(args.output, index=False)


if __name__ == "__main__":
    main()

