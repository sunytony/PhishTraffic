"""Extract the 19 URL features used by PhishTraffic."""

from __future__ import annotations

import argparse
import math
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd

from feature_schema import URL_FEATURES


ENGLISH_LETTER_FREQ = {
    "a": 8.167,
    "b": 1.492,
    "c": 2.782,
    "d": 4.253,
    "e": 12.702,
    "f": 2.228,
    "g": 2.015,
    "h": 6.094,
    "i": 6.966,
    "j": 0.153,
    "k": 0.772,
    "l": 4.025,
    "m": 2.406,
    "n": 6.749,
    "o": 7.507,
    "p": 1.929,
    "q": 0.095,
    "r": 5.987,
    "s": 6.327,
    "t": 9.056,
    "u": 2.758,
    "v": 0.978,
    "w": 2.360,
    "x": 0.150,
    "y": 1.974,
    "z": 0.074,
}
ENGLISH_DIST = {
    character: frequency / 100
    for character, frequency in ENGLISH_LETTER_FREQ.items()
}
TLDS = [
    ".com",
    ".net",
    ".org",
    ".info",
    ".biz",
    ".co",
    ".gov",
    ".edu",
    ".io",
    ".me",
    ".us",
    ".uk",
    ".de",
    ".ru",
    ".cn",
]
PUNCTUATION = [".", "!", "&", ",", "#", "$", "%"]


def character_distribution(value: str) -> dict[str, float]:
    letters = re.findall(r"[a-z]", value.lower())
    if not letters:
        return {}
    counts = Counter(letters)
    total = len(letters)
    return {character: count / total for character, count in counts.items()}


def kl_divergence(
    observed: dict[str, float],
    reference: dict[str, float],
    epsilon: float = 1e-10,
) -> float:
    result = 0.0
    for character in set(observed) | set(reference):
        observed_value = observed.get(character, 0.0)
        reference_value = reference.get(character, epsilon)
        if observed_value > 0:
            result += observed_value * math.log(observed_value / reference_value)
    return result


def string_entropy(value: str) -> float:
    if not value:
        return 0.0
    counts = Counter(value)
    length = len(value)
    return -sum(
        (count / length) * math.log2(count / length)
        for count in counts.values()
    )


def digit_letter_ratio(value: str) -> float:
    if not value:
        return 0.0
    digits = sum(character.isdigit() for character in value)
    letters = sum(character.isalpha() for character in value)
    if letters == 0:
        return math.inf if digits else 0.0
    return digits / letters


def count_tlds_in_path(url: str) -> int:
    path = urlparse(url).path.lower()
    pattern = re.compile(
        r"(" + "|".join(re.escape(tld) for tld in TLDS) + r")\b"
    )
    return len(pattern.findall(path))


def count_subdomains(url: str) -> int:
    hostname = urlparse(url).hostname or ""
    parts = hostname.split(".")
    return max(0, len(parts) - 2)


def vowel_consonant_ratio(url: str) -> float:
    hostname = (urlparse(url).hostname or "").lower()
    letters = re.findall(r"[a-z]", hostname)
    vowels = sum(character in "aeiou" for character in letters)
    consonants = sum(character not in "aeiou" for character in letters)
    if consonants == 0:
        return math.inf if vowels else 0.0
    return vowels / consonants


def extract_url_features(url: str) -> dict[str, float | int]:
    """Return one ordered URL-feature record."""
    if not isinstance(url, str) or not url.strip():
        raise ValueError("url must be a non-empty string")
    url = url.strip()
    parsed = urlparse(url)
    hostname = parsed.hostname or ""
    punctuation = Counter(url)
    values: dict[str, float | int] = {
        "kl_divergence": kl_divergence(
            character_distribution(url), ENGLISH_DIST
        ),
        "string_entropy": string_entropy(url),
        "digit_letter_ratio": digit_letter_ratio(url),
        "count_tlds_in_path": count_tlds_in_path(url),
        "count_dashes_in_path": parsed.path.count("-"),
        "url_length": len(url),
        "count_subdomains": count_subdomains(url),
        "is_very_long_hostname": int(len(hostname) > 22),
        "dot_frequency": punctuation.get(".", 0),
        "exclamation_frequency": punctuation.get("!", 0),
        "and_frequency": punctuation.get("&", 0),
        "comma_frequency": punctuation.get(",", 0),
        "hashtag_frequency": punctuation.get("#", 0),
        "dollar_frequency": punctuation.get("$", 0),
        "percent_frequency": punctuation.get("%", 0),
        "count_colons_in_hostname": parsed.netloc.count(":"),
        "vowel_consonant_ratio": vowel_consonant_ratio(url),
        "is_very_short_hostname": int(len(hostname) < 5),
        "has_at_symbol": int("@" in url),
    }
    if list(values) != URL_FEATURES:
        raise RuntimeError("URL feature schema mismatch")
    return values


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--url-column", default="url")
    parser.add_argument("--id-column")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    frame = pd.read_csv(args.input)
    if args.url_column not in frame:
        raise ValueError(f"missing URL column: {args.url_column}")
    if args.id_column and args.id_column not in frame:
        raise ValueError(f"missing identifier column: {args.id_column}")

    records = [
        extract_url_features(str(value))
        for value in frame[args.url_column].tolist()
    ]
    output = pd.DataFrame(records, columns=URL_FEATURES)
    if args.id_column:
        output.insert(0, args.id_column, frame[args.id_column].values)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(args.output, index=False)


if __name__ == "__main__":
    main()

