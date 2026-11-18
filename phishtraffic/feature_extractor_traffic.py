"""Extract the 102 packet-timing and packet-length traffic features."""

from __future__ import annotations

import argparse
import math
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scapy.all import IP, rdpcap
from scipy.stats import kurtosis, skew

from feature_schema import TRAFFIC_FEATURES, TRAFFIC_STATS


def is_local(address: str, local_prefix: str) -> bool:
    return str(address).startswith(local_prefix)


def first_ipv4_time(packets) -> float:
    for packet in packets:
        if IP in packet:
            return float(packet.time)
    raise ValueError("PCAP contains no IPv4 packet")


def find_server(packets, local_prefix: str) -> str:
    """Return the first non-local IPv4 source, matching the original rule."""
    for packet in packets:
        if IP in packet and not is_local(packet[IP].src, local_prefix):
            return str(packet[IP].src)
    raise ValueError("could not identify a non-local server source")


def inter_arrivals(packets) -> np.ndarray:
    times = np.asarray(
        [float(packet.time) for packet in packets], dtype=float
    )
    if len(times) < 2:
        return np.asarray([], dtype=float)
    return np.asarray(
        [float(f"{difference:.6f}") for difference in np.diff(times)],
        dtype=float,
    )


def signed_lengths(packets, local_prefix: str) -> np.ndarray:
    return np.asarray(
        [
            len(packet)
            if is_local(packet[IP].src, local_prefix)
            else -len(packet)
            for packet in packets
        ],
        dtype=float,
    )


def nearest_percentiles(values: np.ndarray) -> list[float]:
    quantiles = [10, 20, 30, 40, 50, 60, 70, 80, 90]
    try:
        result = np.percentile(values, quantiles, method="nearest")
    except TypeError:
        result = np.percentile(
            values, quantiles, interpolation="nearest"
        )
    return [float(value) for value in result]


def feature_vector(values) -> list[float]:
    values = np.asarray(values, dtype=float)
    if not len(values):
        return [math.nan] * len(TRAFFIC_STATS)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return [
            float(np.max(values)),
            float(np.min(values)),
            float(np.mean(values)),
            float(np.median(np.abs(values - np.median(values)))),
            float(np.std(values)),
            float(np.var(values)),
            float(skew(values)) if len(values) >= 3 else math.nan,
            float(kurtosis(values, fisher=True))
            if len(values) >= 4
            else math.nan,
            *nearest_percentiles(values),
        ]


def extract_traffic_features(
    pcap_path: str | Path,
    local_prefix: str = "192.168",
    window_seconds: float | None = None,
) -> dict[str, float]:
    """Extract one traffic-feature record from a PCAP or PCAPNG file."""
    path = Path(pcap_path)
    packets = rdpcap(str(path))
    start = first_ipv4_time(packets)
    if window_seconds is not None:
        if window_seconds <= 0:
            raise ValueError("window_seconds must be positive")
        cutoff = start + float(window_seconds)
        packets = [
            packet
            for packet in packets
            if IP in packet and float(packet.time) <= cutoff
        ]

    server_ip = find_server(packets, local_prefix)
    total = [
        packet
        for packet in packets
        if IP in packet
        and (
            str(packet[IP].src) == server_ip
            or str(packet[IP].dst) == server_ip
        )
    ]
    if not total:
        raise ValueError("no packets remain for the identified server")
    uplink = [
        packet
        for packet in total
        if is_local(packet[IP].src, local_prefix)
    ]
    downlink = [
        packet
        for packet in total
        if is_local(packet[IP].dst, local_prefix)
    ]

    vector = (
        feature_vector(inter_arrivals(total))
        + feature_vector(inter_arrivals(downlink))
        + feature_vector(inter_arrivals(uplink))
        + feature_vector(signed_lengths(total, local_prefix))
        + feature_vector(signed_lengths(downlink, local_prefix))
        + feature_vector(signed_lengths(uplink, local_prefix))
    )
    if len(vector) != len(TRAFFIC_FEATURES):
        raise RuntimeError("traffic feature schema mismatch")
    return dict(zip(TRAFFIC_FEATURES, vector))


def discover_pcaps(
    input_dir: Path, pattern: str, recursive: bool
) -> list[Path]:
    iterator = input_dir.rglob(pattern) if recursive else input_dir.glob(pattern)
    paths = sorted(path for path in iterator if path.is_file())
    if pattern == "*.pcap*":
        paths = [
            path
            for path in paths
            if path.suffix.lower() in {".pcap", ".pcapng"}
        ]
    return paths


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--glob", default="*.pcap*")
    parser.add_argument("--recursive", action="store_true")
    parser.add_argument("--local-prefix", default="192.168")
    parser.add_argument("--window-seconds", type=float)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    paths = discover_pcaps(args.input_dir, args.glob, args.recursive)
    if not paths:
        raise FileNotFoundError(
            f"no PCAP files found under {args.input_dir}"
        )

    rows = []
    root = args.input_dir.resolve()
    for path in paths:
        record = extract_traffic_features(
            path,
            local_prefix=args.local_prefix,
            window_seconds=args.window_seconds,
        )
        try:
            filename = str(path.resolve().relative_to(root))
        except ValueError:
            filename = path.name
        rows.append({"filename": filename, **record})

    output = pd.DataFrame(
        rows, columns=["filename", *TRAFFIC_FEATURES]
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(args.output, index=False)


if __name__ == "__main__":
    main()

