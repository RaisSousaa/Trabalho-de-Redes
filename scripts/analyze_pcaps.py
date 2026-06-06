import os
import re
import csv
import subprocess

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAPTURES_DIR = os.path.join(BASE_DIR, "captures")
RESULTS_DIR = os.path.join(BASE_DIR, "results")

os.makedirs(RESULTS_DIR, exist_ok=True)

OUTPUT_FILE = os.path.join(RESULTS_DIR, "pcap_summary.csv")


def run_tcpdump(pcap_path):
    command = ["tcpdump", "-tt", "-nn", "-r", pcap_path]

    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    return result.stdout.splitlines()


def analyze_pcap(filename):
    pcap_path = os.path.join(CAPTURES_DIR, filename)
    file_size_bytes = os.path.getsize(pcap_path)

    lines = run_tcpdump(pcap_path)

    packet_count = 0
    first_timestamp = None
    last_timestamp = None
    payload_sum_bytes = 0

    for line in lines:
        if not line.strip():
            continue

        packet_count += 1

        parts = line.split()
        try:
            timestamp = float(parts[0])
            if first_timestamp is None:
                first_timestamp = timestamp
            last_timestamp = timestamp
        except Exception:
            pass

        match = re.search(r"length (\d+)", line)
        if match:
            payload_sum_bytes += int(match.group(1))

    duration = 0

    if first_timestamp is not None and last_timestamp is not None:
        duration = last_timestamp - first_timestamp

    name_without_ext = filename.replace(".pcap", "")
    protocol, scenario = name_without_ext.split("_")

    protocol = protocol.upper()

    if protocol == "RUDP":
        protocol = "R-UDP"

    return {
        "pcap_file": filename,
        "protocol": protocol,
        "scenario": scenario,
        "packet_count": packet_count,
        "pcap_file_size_bytes": file_size_bytes,
        "pcap_duration_seconds": f"{duration:.6f}",
        "payload_sum_bytes_tcpdump": payload_sum_bytes
    }


def main():
    pcaps = sorted([
        file for file in os.listdir(CAPTURES_DIR)
        if file.endswith(".pcap")
    ])

    if not pcaps:
        print("[ERRO] Nenhum arquivo .pcap encontrado em captures/")
        return

    rows = []

    for pcap in pcaps:
        print(f"[INFO] Analisando {pcap}...")
        rows.append(analyze_pcap(pcap))

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as csvfile:
        fieldnames = [
            "pcap_file",
            "protocol",
            "scenario",
            "packet_count",
            "pcap_file_size_bytes",
            "pcap_duration_seconds",
            "payload_sum_bytes_tcpdump"
        ]

        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print("\n[OK] Resumo das capturas salvo em:")
    print(OUTPUT_FILE)


if __name__ == "__main__":
    main()