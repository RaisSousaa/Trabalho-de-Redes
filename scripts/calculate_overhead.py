import os
import json
import struct
import math
import hashlib
import csv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FILE_PATH = os.path.join(BASE_DIR, "files", "arquivo_1mb.bin")
RESULTS_DIR = os.path.join(BASE_DIR, "results")
OUTPUT_FILE = os.path.join(RESULTS_DIR, "rudp_overhead.csv")

CUSTOM_AUTH_HASH = "61ba76f8225749bfe1582d6d0337bad0f9098b590d6af2949e0a3b3ea5f17055"
CHUNK_SIZE = 1024


def build_header_size(header):
    header_json = json.dumps(header)
    header_bytes = header_json.encode("utf-8")

    # 4 bytes do struct.pack("!I", len(header_bytes)) + JSON
    return 4 + len(header_bytes)


def calculate_checksum(data):
    return hashlib.sha256(data).hexdigest()


def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)

    filesize = os.path.getsize(FILE_PATH)
    total_data_packets = math.ceil(filesize / CHUNK_SIZE)

    data_overheads = []
    payload_bytes = 0

    with open(FILE_PATH, "rb") as file:
        sequence = 0

        while True:
            data = file.read(CHUNK_SIZE)

            if not data:
                break

            data_header = {
                "X-Custom-Auth": CUSTOM_AUTH_HASH,
                "type": "DATA",
                "filename": os.path.basename(FILE_PATH),
                "sequence": sequence,
                "checksum": calculate_checksum(data)
            }

            data_overheads.append(build_header_size(data_header))
            payload_bytes += len(data)

            sequence += 1

    start_header = {
        "X-Custom-Auth": CUSTOM_AUTH_HASH,
        "type": "START",
        "filename": os.path.basename(FILE_PATH),
        "filesize": filesize,
        "total_packets": total_data_packets
    }

    end_header = {
        "X-Custom-Auth": CUSTOM_AUTH_HASH,
        "type": "END",
        "filename": os.path.basename(FILE_PATH)
    }

    ack_start_header = {
        "X-Custom-Auth": CUSTOM_AUTH_HASH,
        "type": "ACK",
        "ack_for": "START",
        "sequence": -1,
        "status": "OK"
    }

    ack_data_header = {
        "X-Custom-Auth": CUSTOM_AUTH_HASH,
        "type": "ACK",
        "ack_for": "DATA",
        "sequence": 0,
        "status": "OK"
    }

    ack_end_header = {
        "X-Custom-Auth": CUSTOM_AUTH_HASH,
        "type": "ACK",
        "ack_for": "END",
        "sequence": total_data_packets,
        "status": "OK"
    }

    start_overhead = build_header_size(start_header)
    end_overhead = build_header_size(end_header)

    ack_start_overhead = build_header_size(ack_start_header)
    ack_data_overhead = build_header_size(ack_data_header)
    ack_end_overhead = build_header_size(ack_end_header)

    data_overhead_total = sum(data_overheads)
    data_overhead_mean = data_overhead_total / len(data_overheads)

    ack_data_total = ack_data_overhead * total_data_packets

    control_overhead_total = (
        start_overhead
        + end_overhead
        + ack_start_overhead
        + ack_data_total
        + ack_end_overhead
    )

    total_overhead = data_overhead_total + control_overhead_total

    overhead_percent = (total_overhead / payload_bytes) * 100

    rows = [
        ["filesize_bytes", filesize],
        ["chunk_size_bytes", CHUNK_SIZE],
        ["total_data_packets", total_data_packets],
        ["payload_bytes", payload_bytes],
        ["mean_data_header_overhead_bytes", f"{data_overhead_mean:.2f}"],
        ["total_data_header_overhead_bytes", data_overhead_total],
        ["start_packet_overhead_bytes", start_overhead],
        ["end_packet_overhead_bytes", end_overhead],
        ["ack_start_overhead_bytes", ack_start_overhead],
        ["ack_data_overhead_bytes_each", ack_data_overhead],
        ["ack_data_overhead_bytes_total", ack_data_total],
        ["ack_end_overhead_bytes", ack_end_overhead],
        ["control_overhead_total_bytes", control_overhead_total],
        ["total_rudp_overhead_bytes", total_overhead],
        ["overhead_percent_over_payload", f"{overhead_percent:.2f}"],
    ]

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["metric", "value"])
        writer.writerows(rows)

    print("[OK] Overhead calculado e salvo em:")
    print(OUTPUT_FILE)

    print("\nResumo:")
    for metric, value in rows:
        print(f"{metric}: {value}")


if __name__ == "__main__":
    main()