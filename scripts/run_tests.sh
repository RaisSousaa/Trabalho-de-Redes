#!/bin/bash

set -e

PROTOCOL=${1:-all}
SCENARIO_ARG=${2:-all}
RUNS=${3:-1}

FILE_PATH="/app/files/arquivo_1mb.bin"

SCENARIOS=("A" "B" "C")

if [ "$SCENARIO_ARG" != "all" ]; then
  SCENARIOS=("$SCENARIO_ARG")
fi

echo "======================================"
echo " INICIANDO TESTES AUTOMATIZADOS"
echo " Protocolo: $PROTOCOL"
echo " Cenário: $SCENARIO_ARG"
echo " Execuções por cenário: $RUNS"
echo " Arquivo: $FILE_PATH"
echo "======================================"

run_tcp_tests() {
  echo ""
  echo "======================================"
  echo " SUBINDO SERVIDOR TCP"
  echo "======================================"

  docker compose up -d tcp-server
  sleep 2

  for SCENARIO in "${SCENARIOS[@]}"; do
    for RUN in $(seq 1 "$RUNS"); do
      echo ""
      echo "--------------------------------------"
      echo " TCP | Cenário $SCENARIO | Execução $RUN/$RUNS"
      echo "--------------------------------------"

      docker compose run --rm \
        -e SERVER_HOST=tcp-server \
        -e SERVER_PORT=5001 \
        -e FILE_PATH="$FILE_PATH" \
        -e SCENARIO="$SCENARIO" \
        -e RUN_ID="$RUN" \
        client bash -c "bash scripts/tc_config.sh $SCENARIO && python3 client/tcp_client.py"
    done
  done

  echo ""
  echo "======================================"
  echo " PARANDO SERVIDOR TCP"
  echo "======================================"

  docker compose stop tcp-server
}

run_rudp_tests() {
  echo ""
  echo "======================================"
  echo " SUBINDO SERVIDOR R-UDP"
  echo "======================================"

  docker compose up -d rudp-server
  sleep 2

  for SCENARIO in "${SCENARIOS[@]}"; do
    for RUN in $(seq 1 "$RUNS"); do
      echo ""
      echo "--------------------------------------"
      echo " R-UDP | Cenário $SCENARIO | Execução $RUN/$RUNS"
      echo "--------------------------------------"

      docker compose run --rm \
        -e SERVER_HOST=rudp-server \
        -e SERVER_PORT=5003 \
        -e FILE_PATH="$FILE_PATH" \
        -e SCENARIO="$SCENARIO" \
        -e RUN_ID="$RUN" \
        client bash -c "bash scripts/tc_config.sh $SCENARIO && python3 client/rudp_client.py"
    done
  done

  echo ""
  echo "======================================"
  echo " PARANDO SERVIDOR R-UDP"
  echo "======================================"

  docker compose stop rudp-server
}

case "$PROTOCOL" in
  tcp)
    run_tcp_tests
    ;;

  rudp)
    run_rudp_tests
    ;;

  all)
    run_tcp_tests
    run_rudp_tests
    ;;

  *)
    echo "Uso:"
    echo "  bash scripts/run_tests.sh [tcp|rudp|all] [A|B|C|all] [numero_de_execucoes]"
    echo ""
    echo "Exemplos:"
    echo "  bash scripts/run_tests.sh tcp A 1"
    echo "  bash scripts/run_tests.sh rudp B 1"
    echo "  bash scripts/run_tests.sh all all 10"
    exit 1
    ;;
esac

echo ""
echo "======================================"
echo " TESTES FINALIZADOS"
echo " Resultados salvos em logs/results.csv"
echo "======================================"
