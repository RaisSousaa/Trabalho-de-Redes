import os
import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LOG_FILE = os.path.join(BASE_DIR, "logs", "results.csv")
RESULTS_DIR = os.path.join(BASE_DIR, "results")

os.makedirs(RESULTS_DIR, exist_ok=True)


def load_data():
    if not os.path.exists(LOG_FILE):
        raise FileNotFoundError(f"Arquivo não encontrado: {LOG_FILE}")

    df = pd.read_csv(LOG_FILE)

    numeric_columns = [
        "run",
        "filesize_bytes",
        "elapsed_time_seconds",
        "throughput_mbps",
        "total_packets",
        "retransmissions",
        "chunk_size",
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    df["scenario"] = pd.Categorical(df["scenario"], categories=["A", "B", "C"], ordered=True)

    return df


def generate_summary(df):
    summary = (
        df.groupby(["protocol", "scenario"], observed=False)
        .agg(
            executions=("run", "count"),
            mean_time_seconds=("elapsed_time_seconds", "mean"),
            min_time_seconds=("elapsed_time_seconds", "min"),
            max_time_seconds=("elapsed_time_seconds", "max"),
            std_time_seconds=("elapsed_time_seconds", "std"),
            mean_throughput_mbps=("throughput_mbps", "mean"),
            min_throughput_mbps=("throughput_mbps", "min"),
            max_throughput_mbps=("throughput_mbps", "max"),
            std_throughput_mbps=("throughput_mbps", "std"),
            mean_retransmissions=("retransmissions", "mean"),
            max_retransmissions=("retransmissions", "max"),
        )
        .reset_index()
    )

    output_path = os.path.join(RESULTS_DIR, "summary_statistics.csv")
    summary.to_csv(output_path, index=False)

    print("\n[OK] Estatísticas salvas em:")
    print(output_path)

    print("\nResumo estatístico:")
    print(summary.to_string(index=False))

    return summary


def plot_throughput(summary):
    pivot = summary.pivot(
        index="scenario",
        columns="protocol",
        values="mean_throughput_mbps"
    )

    ax = pivot.plot(kind="bar", figsize=(8, 5))

    ax.set_title("Throughput médio por cenário")
    ax.set_xlabel("Cenário")
    ax.set_ylabel("Throughput médio (MB/s)")
    ax.grid(axis="y", linestyle="--", alpha=0.7)

    plt.xticks(rotation=0)
    plt.tight_layout()

    output_path = os.path.join(RESULTS_DIR, "throughput_by_scenario.png")
    plt.savefig(output_path, dpi=300)
    plt.close()

    print("[OK] Gráfico salvo em:", output_path)


def plot_time(summary):
    pivot = summary.pivot(
        index="scenario",
        columns="protocol",
        values="mean_time_seconds"
    )

    ax = pivot.plot(kind="bar", figsize=(8, 5))

    ax.set_title("Tempo médio de transferência por cenário")
    ax.set_xlabel("Cenário")
    ax.set_ylabel("Tempo médio (s)")
    ax.grid(axis="y", linestyle="--", alpha=0.7)

    plt.xticks(rotation=0)
    plt.tight_layout()

    output_path = os.path.join(RESULTS_DIR, "time_by_scenario.png")
    plt.savefig(output_path, dpi=300)
    plt.close()

    print("[OK] Gráfico salvo em:", output_path)


def plot_retransmissions(summary):
    rudp_summary = summary[summary["protocol"] == "R-UDP"]

    ax = rudp_summary.plot(
        x="scenario",
        y="mean_retransmissions",
        kind="bar",
        legend=False,
        figsize=(8, 5)
    )

    ax.set_title("Retransmissões médias do R-UDP por cenário")
    ax.set_xlabel("Cenário")
    ax.set_ylabel("Retransmissões médias")
    ax.grid(axis="y", linestyle="--", alpha=0.7)

    plt.xticks(rotation=0)
    plt.tight_layout()

    output_path = os.path.join(RESULTS_DIR, "retransmissions_rudp.png")
    plt.savefig(output_path, dpi=300)
    plt.close()

    print("[OK] Gráfico salvo em:", output_path)


def plot_throughput_std(summary):
    summary = summary.copy()
    summary["label"] = summary["protocol"] + " - " + summary["scenario"].astype(str)

    ax = summary.plot(
        x="label",
        y="std_throughput_mbps",
        kind="bar",
        legend=False,
        figsize=(10, 5)
    )

    ax.set_title("Desvio padrão do throughput")
    ax.set_xlabel("Protocolo e cenário")
    ax.set_ylabel("Desvio padrão do throughput (MB/s)")
    ax.grid(axis="y", linestyle="--", alpha=0.7)

    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()

    output_path = os.path.join(RESULTS_DIR, "throughput_std.png")
    plt.savefig(output_path, dpi=300)
    plt.close()

    print("[OK] Gráfico salvo em:", output_path)


def main():
    df = load_data()

    print("[INFO] Dados carregados:")
    print(df.head().to_string(index=False))

    summary = generate_summary(df)

    plot_throughput(summary)
    plot_time(summary)
    plot_retransmissions(summary)
    plot_throughput_std(summary)

    print("\n[FINALIZADO] Gráficos e estatísticas gerados com sucesso.")


if __name__ == "__main__":
    main()