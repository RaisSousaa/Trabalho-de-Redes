import socket
import os
import struct
import json
import time

HOST = "0.0.0.0"
PORT = 5002
BUFFER_SIZE = 65535

CUSTOM_AUTH_HASH = "61ba76f8225749bfe1582d6d0337bad0f9098b590d6af2949e0a3b3ea5f17055"

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECEIVED_DIR = os.path.join(BASE_DIR, "received")


def parse_packet(packet):
    """
    Estrutura do pacote UDP:
    4 bytes -> tamanho do cabeçalho JSON
    N bytes -> cabeçalho JSON
    restante -> payload do arquivo
    """
    header_size = struct.unpack("!I", packet[:4])[0]
    header_data = packet[4:4 + header_size]
    payload = packet[4 + header_size:]

    header = json.loads(header_data.decode("utf-8"))

    return header, payload


def start_server():
    os.makedirs(RECEIVED_DIR, exist_ok=True)

    server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_socket.bind((HOST, PORT))

    print(f"[SERVIDOR UDP] Aguardando pacotes em {HOST}:{PORT}...")

    file_chunks = {}
    filename = None
    filesize = 0
    total_packets = 0
    start_time = None

    while True:
        packet, client_address = server_socket.recvfrom(BUFFER_SIZE)

        header, payload = parse_packet(packet)

        received_auth = header.get("X-Custom-Auth")
        packet_type = header.get("type")

        if received_auth != CUSTOM_AUTH_HASH:
            print("[SERVIDOR UDP] Pacote ignorado: X-Custom-Auth inválido.")
            continue

        if packet_type == "START":
            filename = header.get("filename")
            filesize = int(header.get("filesize"))
            total_packets = int(header.get("total_packets"))

            file_chunks = {}
            start_time = time.time()

            print(f"\n[SERVIDOR UDP] Iniciando recebimento de arquivo.")
            print(f"[SERVIDOR UDP] Cliente: {client_address}")
            print(f"[SERVIDOR UDP] Arquivo: {filename}")
            print(f"[SERVIDOR UDP] Tamanho esperado: {filesize} bytes")
            print(f"[SERVIDOR UDP] Total de pacotes esperado: {total_packets}")

        elif packet_type == "DATA":
            sequence = int(header.get("sequence"))
            file_chunks[sequence] = payload

            print(f"[SERVIDOR UDP] Pacote recebido: sequência {sequence}")

        elif packet_type == "END":
            print("[SERVIDOR UDP] Pacote END recebido. Montando arquivo...")

            if filename is None:
                print("[SERVIDOR UDP] Erro: nenhum arquivo iniciado.")
                continue

            output_path = os.path.join(RECEIVED_DIR, f"recebido_udp_{filename}")

            with open(output_path, "wb") as file:
                for sequence in sorted(file_chunks.keys()):
                    file.write(file_chunks[sequence])

            end_time = time.time()
            elapsed_time = end_time - start_time

            received_bytes = os.path.getsize(output_path)
            throughput_bps = received_bytes / elapsed_time
            throughput_mbps = throughput_bps / (1024 * 1024)

            print(f"[SERVIDOR UDP] Arquivo salvo em: {output_path}")
            print(f"[SERVIDOR UDP] Pacotes recebidos: {len(file_chunks)} de {total_packets}")
            print(f"[SERVIDOR UDP] Bytes recebidos: {received_bytes}")
            print(f"[SERVIDOR UDP] Tempo de recebimento: {elapsed_time:.6f} segundos")
            print(f"[SERVIDOR UDP] Throughput: {throughput_mbps:.6f} MB/s")

            if received_bytes == filesize and len(file_chunks) == total_packets:
                print("[SERVIDOR UDP] Arquivo recebido aparentemente completo.")
            else:
                print("[SERVIDOR UDP] Atenção: arquivo incompleto ou com pacotes ausentes.")

            print("[SERVIDOR UDP] Aguardando nova transferência...")


if __name__ == "__main__":
    start_server()