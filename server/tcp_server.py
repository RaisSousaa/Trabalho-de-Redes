import socket
import os
import struct
import time
import json

HOST = "0.0.0.0"
PORT = 5001
BUFFER_SIZE = 4096

CUSTOM_AUTH_HASH = "61ba76f8225749bfe1582d6d0337bad0f9098b590d6af2949e0a3b3ea5f17055"

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECEIVED_DIR = os.path.join(BASE_DIR, "received")


def recv_exact(connection, num_bytes):
    """
    Recebe exatamente num_bytes do socket.
    O TCP pode entregar os dados em partes, por isso essa função é necessária.
    """
    data = b""

    while len(data) < num_bytes:
        packet = connection.recv(num_bytes - len(data))

        if not packet:
            raise ConnectionError("Conexão encerrada antes de receber todos os dados.")

        data += packet

    return data


def start_server():
    os.makedirs(RECEIVED_DIR, exist_ok=True)

    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    server_socket.bind((HOST, PORT))
    server_socket.listen(1)

    print(f"[SERVIDOR TCP] Aguardando conexão em {HOST}:{PORT}...")

    while True:
        connection, address = server_socket.accept()

        print(f"\n[SERVIDOR TCP] Cliente conectado: {address}")

        try:
            start_time = time.time()

            # 1. Recebe o tamanho do cabeçalho JSON: 4 bytes
            header_size_data = recv_exact(connection, 4)
            header_size = struct.unpack("!I", header_size_data)[0]

            # 2. Recebe o cabeçalho JSON
            header_data = recv_exact(connection, header_size)
            header_json = header_data.decode("utf-8")
            header = json.loads(header_json)

            received_auth = header.get("X-Custom-Auth")
            filename = header.get("filename")
            filesize = int(header.get("filesize"))

            print("[SERVIDOR TCP] Cabeçalho recebido:")
            print(header_json)

            # 3. Valida o X-Custom-Auth
            if received_auth != CUSTOM_AUTH_HASH:
                print("[SERVIDOR TCP] X-Custom-Auth inválido.")
                connection.sendall(b"AUTH_ERROR")
                connection.close()
                continue

            print("[SERVIDOR TCP] X-Custom-Auth validado com sucesso.")

            output_path = os.path.join(RECEIVED_DIR, f"recebido_{filename}")

            print(f"[SERVIDOR TCP] Nome do arquivo: {filename}")
            print(f"[SERVIDOR TCP] Tamanho esperado: {filesize} bytes")

            received_bytes = 0

            with open(output_path, "wb") as file:
                while received_bytes < filesize:
                    remaining = filesize - received_bytes
                    data = connection.recv(min(BUFFER_SIZE, remaining))

                    if not data:
                        break

                    file.write(data)
                    received_bytes += len(data)

            end_time = time.time()
            elapsed_time = end_time - start_time

            throughput_bps = received_bytes / elapsed_time
            throughput_mbps = throughput_bps / (1024 * 1024)

            print(f"[SERVIDOR TCP] Arquivo salvo em: {output_path}")
            print(f"[SERVIDOR TCP] Bytes recebidos: {received_bytes}")
            print(f"[SERVIDOR TCP] Tempo de recebimento: {elapsed_time:.6f} segundos")
            print(f"[SERVIDOR TCP] Throughput: {throughput_mbps:.6f} MB/s")

            connection.sendall(b"OK")

        except Exception as error:
            print(f"[ERRO] {error}")

        finally:
            connection.close()
            print("[SERVIDOR TCP] Conexão encerrada.")


if __name__ == "__main__":
    start_server()