import os
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

APP_LOG = os.path.join(BASE_DIR, "logs", "results.csv")
PCAP_LOG = os.path.join(BASE_DIR, "results", "pcap_summary.csv")
RESULTS_DIR = os.path.join(BASE_DIR, "results")
OUTPUT_FILE = os.path.join(RESULTS_DIR, "cross_validation.csv")

os.makedirs(RESULTS_DIR, exist_ok=True)


def main():
    app_df = pd.read_csv(APP_LOG)
    pcap_df = pd.read_csv(PCAP_LOG)

    app_df["elapsed_time_seconds"] = pd.to_numeric(
        app_df["elapsed_time_seconds"],
        errors="coerce"
    )

    pcap_df["pcap_duration_seconds"] = pd.to_numeric(
        pcap_df["pcap_duration_seconds"],
        errors="coerce"
    )

    # Usa apenas as execuções das capturas, se existirem no log
    pcap_runs = app_df[app_df["run"].astype(str).str.startswith("pcap")].copy()

    if pcap_runs.empty:
        print("[AVISO] Não foram encontradas execuções pcap_* em logs/results.csv.")
        print("[INFO] Usando a média das execuções oficiais por protocolo e cenário.")

        app_summary = (
            app_df
            .groupby(["protocol", "scenario"], as_index=False)
            .agg(
                app_time_seconds=("elapsed_time_seconds", "mean"),
                app_throughput_mbps=("throughput_mbps", "mean")
            )
        )
    else:
        app_summary = (
            pcap_runs
            .groupby(["protocol", "scenario"], as_index=False)
            .agg(
                app_time_seconds=("elapsed_time_seconds", "mean"),
                app_throughput_mbps=("throughput_mbps", "mean")
            )
        )

    merged = pd.merge(
        app_summary,
        pcap_df,
        on=["protocol", "scenario"],
        how="inner"
    )

    merged["absolute_time_difference_seconds"] = (
        merged["app_time_seconds"] - merged["pcap_duration_seconds"]
    ).abs()

    merged["relative_time_difference_percent"] = (
        merged["absolute_time_difference_seconds"] / merged["app_time_seconds"]
    ) * 100

    merged = merged[
        [
            "protocol",
            "scenario",
            "app_time_seconds",
            "pcap_duration_seconds",
            "absolute_time_difference_seconds",
            "relative_time_difference_percent",
            "app_throughput_mbps",
            "packet_count",
            "payload_sum_bytes_tcpdump",
            "pcap_file",
        ]
    ]

    merged.to_csv(OUTPUT_FILE, index=False)

    print("[OK] Validação cruzada salva em:")
    print(OUTPUT_FILE)

    print("\nResumo:")
    print(merged.to_string(index=False))


if __name__ == "__main__":
    main()