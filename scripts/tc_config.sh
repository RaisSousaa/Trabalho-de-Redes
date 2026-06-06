#!/bin/bash

INTERFACE="eth0"
SCENARIO="$1"

echo "[TC] Limpando configuração anterior em $INTERFACE..."
tc qdisc del dev "$INTERFACE" root 2>/dev/null || true

case "$SCENARIO" in
  A|a)
    echo "[TC] Aplicando Cenário A: 0% perda / 10ms delay"
    tc qdisc add dev "$INTERFACE" root netem delay 10ms loss 0%
    ;;

  B|b)
    echo "[TC] Aplicando Cenário B: 5% perda / 50ms delay"
    tc qdisc add dev "$INTERFACE" root netem delay 50ms loss 5%
    ;;

  C|c)
    echo "[TC] Aplicando Cenário C: 10% perda / 100ms delay"
    tc qdisc add dev "$INTERFACE" root netem delay 100ms loss 10%
    ;;

  reset)
    echo "[TC] Configuração removida."
    ;;

  show)
    echo "[TC] Configuração atual:"
    tc qdisc show dev "$INTERFACE"
    ;;

  *)
    echo "Uso: bash scripts/tc_config.sh [A|B|C|reset|show]"
    echo ""
    echo "A     -> 0% perda / 10ms delay"
    echo "B     -> 5% perda / 50ms delay"
    echo "C     -> 10% perda / 100ms delay"
    echo "reset -> remove configuração"
    echo "show  -> mostra configuração atual"
    exit 1
    ;;
esac

echo "[TC] Estado atual:"
tc qdisc show dev "$INTERFACE"