import socket
import os
import struct
import json
import time
import math
import csv

HOST = "127.0.0.1"
PORT = 5002
CHUNK_SIZE = 1024

CUSTOM_AUTH_HASH = "61ba76f8225749bfe1582d6d0337bad0f9098b590d6af2949e0a3b3ea5f17055"

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_FILE_PATH = os.getenv(
    "FILE_PATH",
    os.path.join(BASE_DIR, "files", "arquivo_1mb.bin")
)
LOGS_DIR = os.path.join(BASE_DIR, "logs")
LOG_FILE = os.path.join(LOGS_DIR, "udp_results.csv")


def build_packet(header, payload=b""):
    """
    Monta um pacote UDP com:
    4 bytes -> tamanho do cabeçalho
    N bytes -> cabeçalho JSON
    restante -> payload
    """
    header_json = json.dumps(header)
    header_bytes = header_json.encode("utf-8")

    packet = struct.pack("!I", len(header_bytes)) + header_bytes + payload

    return packet


def save_log(filename, filesize, elapsed_time, throughput_mbps, total_packets):
    os.makedirs(LOGS_DIR, exist_ok=True)

    file_exists = os.path.exists(LOG_FILE)

    with open(LOG_FILE, "a", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)

        if not file_exists:
            writer.writerow([
                "protocol",
                "filename",
                "filesize_bytes",
                "elapsed_time_seconds",
                "throughput_mbps",
                "total_packets"
            ])

        writer.writerow([
            "UDP",
            filename,
            filesize,
            f"{elapsed_time:.6f}",
            f"{throughput_mbps:.6f}",
            total_packets
        ])


def send_file(file_path):
    if not os.path.exists(file_path):
        print(f"[ERRO] Arquivo não encontrado: {file_path}")
        return

    filename = os.path.basename(file_path)
    filesize = os.path.getsize(file_path)
    total_packets = math.ceil(filesize / CHUNK_SIZE)

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    print("[CLIENTE UDP] Iniciando envio de arquivo...")
    print(f"[CLIENTE UDP] Arquivo: {filename}")
    print(f"[CLIENTE UDP] Tamanho: {filesize} bytes")
    print(f"[CLIENTE UDP] Total de pacotes: {total_packets}")

    try:
        start_time = time.time()

        # Pacote START
        start_header = {
            "X-Custom-Auth": CUSTOM_AUTH_HASH,
            "type": "START",
            "filename": filename,
            "filesize": filesize,
            "total_packets": total_packets
        }

        start_packet = build_packet(start_header)

        # Envia START algumas vezes para aumentar a chance de o servidor receber
        for _ in range(3):
            client_socket.sendto(start_packet, (HOST, PORT))
            time.sleep(0.05)

        sent_bytes = 0
        sequence = 0

        with open(file_path, "rb") as file:
            while True:
                data = file.read(CHUNK_SIZE)

                if not data:
                    break

                data_header = {
                    "X-Custom-Auth": CUSTOM_AUTH_HASH,
                    "type": "DATA",
                    "filename": filename,
                    "sequence": sequence
                }

                packet = build_packet(data_header, data)
                client_socket.sendto(packet, (HOST, PORT))

                # Pequena pausa para reduzir perda por envio rápido demais
                time.sleep(0.002)

                sent_bytes += len(data)

                print(f"[CLIENTE UDP] Pacote enviado: sequência {sequence}")

                sequence += 1

        # Pacote END
        end_header = {
            "X-Custom-Auth": CUSTOM_AUTH_HASH,
            "type": "END",
            "filename": filename
        }

        end_packet = build_packet(end_header)

        # Envia END várias vezes, pois no UDP esse pacote pode ser perdido
        for _ in range(5):
            client_socket.sendto(end_packet, (HOST, PORT))
            time.sleep(0.05)

        end_time = time.time()
        elapsed_time = end_time - start_time

        throughput_bps = sent_bytes / elapsed_time
        throughput_mbps = throughput_bps / (1024 * 1024)

        print("[CLIENTE UDP] Envio finalizado.")
        print(f"[CLIENTE UDP] Bytes enviados: {sent_bytes}")
        print(f"[CLIENTE UDP] Tempo de envio: {elapsed_time:.6f} segundos")
        print(f"[CLIENTE UDP] Throughput: {throughput_mbps:.6f} MB/s")

        save_log(filename, filesize, elapsed_time, throughput_mbps, total_packets)

    except Exception as error:
        print(f"[ERRO] {error}")

    finally:
        client_socket.close()
        print("[CLIENTE UDP] Socket encerrado.")


if __name__ == "__main__":
    send_file(DEFAULT_FILE_PATH)