import socket
import os
import struct
import json
import time
import hashlib

HOST = "0.0.0.0"
PORT = 5003
BUFFER_SIZE = 65535

CUSTOM_AUTH_HASH = "61ba76f8225749bfe1582d6d0337bad0f9098b590d6af2949e0a3b3ea5f17055"

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECEIVED_DIR = os.path.join(BASE_DIR, "received")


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


def send_ack(server_socket, client_address, ack_for, sequence, status="OK"):
    ack_header = {
        "X-Custom-Auth": CUSTOM_AUTH_HASH,
        "type": "ACK",
        "ack_for": ack_for,
        "sequence": sequence,
        "status": status
    }

    ack_packet = build_packet(ack_header)
    server_socket.sendto(ack_packet, client_address)


def start_server():
    os.makedirs(RECEIVED_DIR, exist_ok=True)

    server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    server_socket.bind((HOST, PORT))

    print(f"[SERVIDOR R-UDP] Aguardando pacotes em {HOST}:{PORT}...")

    current_file = None
    output_path = None
    filename = None
    filesize = 0
    total_packets = 0
    expected_sequence = 0
    received_bytes = 0
    start_time = None

    while True:
        try:
            packet, client_address = server_socket.recvfrom(BUFFER_SIZE)
            header, payload = parse_packet(packet)

            received_auth = header.get("X-Custom-Auth")
            packet_type = header.get("type")

            if received_auth != CUSTOM_AUTH_HASH:
                print("[SERVIDOR R-UDP] Pacote ignorado: X-Custom-Auth inválido.")
                continue

            if packet_type == "START":
                filename = header.get("filename")
                filesize = int(header.get("filesize"))
                total_packets = int(header.get("total_packets"))

                output_path = os.path.join(RECEIVED_DIR, f"recebido_rudp_{filename}")

                if current_file:
                    current_file.close()

                current_file = open(output_path, "wb")

                expected_sequence = 0
                received_bytes = 0
                start_time = time.time()

                print("\n[SERVIDOR R-UDP] Iniciando recebimento confiável.")
                print(f"[SERVIDOR R-UDP] Cliente: {client_address}")
                print(f"[SERVIDOR R-UDP] Arquivo: {filename}")
                print(f"[SERVIDOR R-UDP] Tamanho esperado: {filesize} bytes")
                print(f"[SERVIDOR R-UDP] Total de pacotes esperado: {total_packets}")

                send_ack(server_socket, client_address, "START", -1)

            elif packet_type == "DATA":
                sequence = int(header.get("sequence"))
                received_checksum = header.get("checksum")
                calculated_checksum = calculate_checksum(payload)

                if current_file is None:
                    print("[SERVIDOR R-UDP] DATA recebido antes de START. Ignorando.")
                    continue

                if received_checksum != calculated_checksum:
                    print(f"[SERVIDOR R-UDP] Checksum inválido no pacote {sequence}.")
                    send_ack(server_socket, client_address, "DATA", sequence, status="CHECKSUM_ERROR")
                    continue

                if sequence == expected_sequence:
                    current_file.write(payload)
                    received_bytes += len(payload)

                    print(f"[SERVIDOR R-UDP] Pacote aceito: sequência {sequence}")

                    send_ack(server_socket, client_address, "DATA", sequence)

                    expected_sequence += 1

                elif sequence < expected_sequence:
                    print(f"[SERVIDOR R-UDP] Pacote duplicado recebido: sequência {sequence}")

                    send_ack(server_socket, client_address, "DATA", sequence)

                else:
                    print(
                        f"[SERVIDOR R-UDP] Pacote fora de ordem. "
                        f"Esperado: {expected_sequence}, recebido: {sequence}"
                    )

                    send_ack(server_socket, client_address, "DATA", expected_sequence - 1, status="OUT_OF_ORDER")

            elif packet_type == "END":
                if current_file:
                    current_file.close()
                    current_file = None

                end_time = time.time()
                elapsed_time = end_time - start_time if start_time else 0

                throughput_bps = received_bytes / elapsed_time if elapsed_time > 0 else 0
                throughput_mbps = throughput_bps / (1024 * 1024)

                print("\n[SERVIDOR R-UDP] Transferência finalizada.")
                print(f"[SERVIDOR R-UDP] Arquivo salvo em: {output_path}")
                print(f"[SERVIDOR R-UDP] Pacotes recebidos corretamente: {expected_sequence} de {total_packets}")
                print(f"[SERVIDOR R-UDP] Bytes recebidos: {received_bytes}")
                print(f"[SERVIDOR R-UDP] Tempo de recebimento: {elapsed_time:.6f} segundos")
                print(f"[SERVIDOR R-UDP] Throughput: {throughput_mbps:.6f} MB/s")

                if received_bytes == filesize and expected_sequence == total_packets:
                    print("[SERVIDOR R-UDP] Arquivo recebido completo e confiável.")
                else:
                    print("[SERVIDOR R-UDP] Atenção: arquivo pode estar incompleto.")

                send_ack(server_socket, client_address, "END", total_packets)

                print("[SERVIDOR R-UDP] Aguardando nova transferência...")

        except Exception as error:
            print(f"[ERRO] {error}")


if __name__ == "__main__":
    start_server()