import socket
import os
import struct
import json
import time
import math
import csv
import hashlib

HOST = os.getenv("SERVER_HOST", "127.0.0.1")
PORT = int(os.getenv("SERVER_PORT", "5003"))
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1024"))
TIMEOUT = float(os.getenv("TIMEOUT", "1.0"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "20"))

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


def build_packet(header, payload=b""):
    header_json = json.dumps(header)
    header_bytes = header_json.encode("utf-8")

    return struct.pack("!I", len(header_bytes)) + header_bytes + payload


def parse_packet(packet):
    header_size = struct.unpack("!I", packet[:4])[0]
    header_data = packet[4:4 + header_size]
    payload = packet[4 + header_size:]

    header = json.loads(header_data.decode("utf-8"))

    return header, payload


def calculate_checksum(data):
    return hashlib.sha256(data).hexdigest()


def save_log(filename, filesize, elapsed_time, throughput_mbps, total_packets, retransmissions):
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
            "R-UDP",
            SCENARIO,
            RUN_ID,
            filename,
            filesize,
            f"{elapsed_time:.6f}",
            f"{throughput_mbps:.6f}",
            total_packets,
            retransmissions,
            CHUNK_SIZE
        ])


def wait_for_ack(client_socket, expected_ack_for, expected_sequence):
    try:
        ack_packet, _ = client_socket.recvfrom(65535)
        ack_header, _ = parse_packet(ack_packet)

        if ack_header.get("X-Custom-Auth") != CUSTOM_AUTH_HASH:
            return False, "AUTH_ERROR"

        if ack_header.get("type") != "ACK":
            return False, "INVALID_TYPE"

        if ack_header.get("ack_for") != expected_ack_for:
            return False, "INVALID_ACK_FOR"

        if int(ack_header.get("sequence")) != expected_sequence:
            return False, "INVALID_SEQUENCE"

        if ack_header.get("status") != "OK":
            return False, ack_header.get("status")

        return True, "OK"

    except socket.timeout:
        return False, "TIMEOUT"

    except Exception as error:
        return False, str(error)


def send_with_retransmission(client_socket, packet, ack_for, sequence):
    retries = 0

    while retries <= MAX_RETRIES:
        client_socket.sendto(packet, (HOST, PORT))

        ack_ok, status = wait_for_ack(client_socket, ack_for, sequence)

        if ack_ok:
            return retries

        retries += 1

        print(
            f"[CLIENTE R-UDP] ACK não recebido ou inválido "
            f"({status}). Retransmitindo {ack_for} seq={sequence}. "
            f"Tentativa {retries}/{MAX_RETRIES}"
        )

    raise TimeoutError(f"Falha ao enviar {ack_for} seq={sequence} após {MAX_RETRIES} tentativas.")


def send_file(file_path):
    if not os.path.exists(file_path):
        print(f"[ERRO] Arquivo não encontrado: {file_path}")
        return

    filename = os.path.basename(file_path)
    filesize = os.path.getsize(file_path)
    total_packets = math.ceil(filesize / CHUNK_SIZE)

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    client_socket.settimeout(TIMEOUT)

    print("[CLIENTE R-UDP] Iniciando envio confiável de arquivo...")
    print(f"[CLIENTE R-UDP] Cenário: {SCENARIO}")
    print(f"[CLIENTE R-UDP] Execução: {RUN_ID}")
    print(f"[CLIENTE R-UDP] Arquivo: {filename}")
    print(f"[CLIENTE R-UDP] Tamanho: {filesize} bytes")
    print(f"[CLIENTE R-UDP] Total de pacotes: {total_packets}")

    sent_bytes = 0
    retransmissions = 0

    try:
        start_time = time.time()

        start_header = {
            "X-Custom-Auth": CUSTOM_AUTH_HASH,
            "type": "START",
            "filename": filename,
            "filesize": filesize,
            "total_packets": total_packets
        }

        start_packet = build_packet(start_header)

        retransmissions += send_with_retransmission(
            client_socket,
            start_packet,
            "START",
            -1
        )

        print("[CLIENTE R-UDP] START confirmado pelo servidor.")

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
                    "sequence": sequence,
                    "checksum": calculate_checksum(data)
                }

                packet = build_packet(data_header, data)

                retransmissions += send_with_retransmission(
                    client_socket,
                    packet,
                    "DATA",
                    sequence
                )

                sent_bytes += len(data)

                if sequence % 100 == 0 or sequence == total_packets - 1:
                    print(f"[CLIENTE R-UDP] Pacote confirmado: sequência {sequence}/{total_packets - 1}")

                sequence += 1

        end_header = {
            "X-Custom-Auth": CUSTOM_AUTH_HASH,
            "type": "END",
            "filename": filename
        }

        end_packet = build_packet(end_header)

        retransmissions += send_with_retransmission(
            client_socket,
            end_packet,
            "END",
            total_packets
        )

        end_time = time.time()
        elapsed_time = end_time - start_time

        throughput_bps = sent_bytes / elapsed_time
        throughput_mbps = throughput_bps / (1024 * 1024)

        print("\n[CLIENTE R-UDP] Envio finalizado com confiabilidade.")
        print(f"[CLIENTE R-UDP] Bytes enviados: {sent_bytes}")
        print(f"[CLIENTE R-UDP] Tempo de envio: {elapsed_time:.6f} segundos")
        print(f"[CLIENTE R-UDP] Throughput: {throughput_mbps:.6f} MB/s")
        print(f"[CLIENTE R-UDP] Retransmissões: {retransmissions}")

        save_log(filename, filesize, elapsed_time, throughput_mbps, total_packets, retransmissions)

    except Exception as error:
        print(f"[ERRO] {error}")

    finally:
        client_socket.close()
        print("[CLIENTE R-UDP] Socket encerrado.")


if __name__ == "__main__":
    send_file(DEFAULT_FILE_PATH)