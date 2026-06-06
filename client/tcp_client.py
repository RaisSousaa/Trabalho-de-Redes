import socket
import os
import struct
import time
import csv
import json
import math

HOST = os.getenv("SERVER_HOST", "127.0.0.1")
PORT = int(os.getenv("SERVER_PORT", "5001"))
BUFFER_SIZE = 4096

SCENARIO = os.getenv("SCENARIO", "LOCAL")
RUN_ID = os.getenv("RUN_ID", "1")

CUSTOM_AUTH_HASH = "61ba76f8225749bfe1582d6d0337bad0f9098b590d6af2949e0a3b3ea5f17055"

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DEFAULT_FILE_PATH = os.getenv(
    "FILE_PATH",
    os.path.join(BASE_DIR, "files", "arquivo_1mb.bin")
)

LOGS_DIR = os.path.join(BASE_DIR, "logs")
LOG_FILE = os.path.join(LOGS_DIR, "results.csv")


def save_log(filename, filesize, elapsed_time, throughput_mbps, total_packets):
    os.makedirs(LOGS_DIR, exist_ok=True)

    file_exists = os.path.exists(LOG_FILE)

    with open(LOG_FILE, "a", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)

        if not file_exists:
            writer.writerow([
                "protocol",
                "scenario",
                "run",
                "filename",
                "filesize_bytes",
                "elapsed_time_seconds",
                "throughput_mbps",
                "total_packets",
                "retransmissions",
                "chunk_size"
            ])

        writer.writerow([
            "TCP",
            SCENARIO,
            RUN_ID,
            filename,
            filesize,
            f"{elapsed_time:.6f}",
            f"{throughput_mbps:.6f}",
            total_packets,
            0,
            BUFFER_SIZE
        ])


def send_file(file_path):
    if not os.path.exists(file_path):
        print(f"[ERRO] Arquivo não encontrado: {file_path}")
        return

    filename = os.path.basename(file_path)
    filesize = os.path.getsize(file_path)
    total_packets = math.ceil(filesize / BUFFER_SIZE)

    print("[CLIENTE TCP] Iniciando envio de arquivo...")
    print(f"[CLIENTE TCP] Cenário: {SCENARIO}")
    print(f"[CLIENTE TCP] Execução: {RUN_ID}")
    print(f"[CLIENTE TCP] Arquivo: {filename}")
    print(f"[CLIENTE TCP] Tamanho: {filesize} bytes")

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    try:
        client_socket.connect((HOST, PORT))
        print(f"[CLIENTE TCP] Conectado ao servidor {HOST}:{PORT}")

        start_time = time.time()

        header = {
            "X-Custom-Auth": CUSTOM_AUTH_HASH,
            "filename": filename,
            "filesize": filesize
        }

        header_json = json.dumps(header)
        header_bytes = header_json.encode("utf-8")

        print("[CLIENTE TCP] Cabeçalho enviado:")
        print(header_json)

        client_socket.sendall(struct.pack("!I", len(header_bytes)))
        client_socket.sendall(header_bytes)

        sent_bytes = 0
        next_progress = 10

        with open(file_path, "rb") as file:
            while True:
                data = file.read(BUFFER_SIZE)

                if not data:
                    break

                client_socket.sendall(data)
                sent_bytes += len(data)

                progress = int((sent_bytes / filesize) * 100)

                if progress >= next_progress:
                    print(f"[CLIENTE TCP] Progresso: {progress}% ({sent_bytes}/{filesize} bytes)")
                    next_progress += 10

        response = client_socket.recv(1024)

        end_time = time.time()
        elapsed_time = end_time - start_time

        throughput_bps = sent_bytes / elapsed_time
        throughput_mbps = throughput_bps / (1024 * 1024)

        if response == b"OK":
            print("[CLIENTE TCP] Servidor confirmou o recebimento.")
        elif response == b"AUTH_ERROR":
            print("[CLIENTE TCP] Servidor recusou: X-Custom-Auth inválido.")
        else:
            print("[CLIENTE TCP] Resposta inesperada do servidor.")

        print(f"[CLIENTE TCP] Bytes enviados: {sent_bytes}")
        print(f"[CLIENTE TCP] Tempo de envio: {elapsed_time:.6f} segundos")
        print(f"[CLIENTE TCP] Throughput: {throughput_mbps:.6f} MB/s")

        save_log(filename, filesize, elapsed_time, throughput_mbps, total_packets)

    except ConnectionRefusedError:
        print("[ERRO] Conexão recusada. Verifique se o servidor TCP está rodando.")

    except Exception as error:
        print(f"[ERRO] {error}")

    finally:
        client_socket.close()
        print("[CLIENTE TCP] Conexão encerrada.")


if __name__ == "__main__":
    send_file(DEFAULT_FILE_PATH)