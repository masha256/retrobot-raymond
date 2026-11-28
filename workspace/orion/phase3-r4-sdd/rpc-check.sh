#!/usr/bin/env bash
# Orion R4 RPC check: run on venus as the env user (stage: orion-stage, prod: orion-prod), e.g.
#   sudo -u orion-stage bash rpc-check.sh /home/orion-stage/shared/.env
# Prints NO secrets: per ORION_*_RPC_URL only the host, the line length, an 8-char sha256 of the key, whether the
# value carries a CR/quote/space, and the provider's answers to eth_chainId, a 2-call batch and a 5,000-block eth_getLogs.
ENV_FILE=${1:-$HOME/shared/.env}
while IFS= read -r line; do
  k=${line%%=*}; v=${line#*=}
  case $k in ORION_*_RPC_URL) ;; *) continue ;; esac
  bad=""; [[ $v == *$'\r'* ]] && bad+=" CR"; [[ $v == *[\"\'\ ]* ]] && bad+=" QUOTE/SPACE"
  u=$(printf %s "$v" | tr -d '\r"'"'"' ')
  host=$(printf %s "$u" | sed -E 's#^https?://([^/]+).*#\1#')
  kh=$(printf %s "${u##*/}" | sha256sum | cut -c1-8)
  echo "== $k host=$host len=${#v} key=$kh${bad:+ BAD:$bad}"
  post() { curl -s -m 20 -w ' [http %{http_code}]' -H 'content-type: application/json' -d "$1" "$u" | cut -c1-240; echo; }
  printf '  chainId: '; post '{"jsonrpc":"2.0","id":1,"method":"eth_chainId","params":[]}'
  head=$(curl -s -m 20 -H 'content-type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"eth_blockNumber","params":[]}' "$u" | sed -nE 's/.*"result":"(0x[0-9a-f]+)".*/\1/p')
  printf '  batch:   '; post '[{"jsonrpc":"2.0","id":1,"method":"eth_chainId","params":[]},{"jsonrpc":"2.0","id":2,"method":"eth_blockNumber","params":[]}]'
  if [ -n "$head" ]; then
    to=$((head - 100)); from=$((to - 5000))
    printf '  getLogs: '; post "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"eth_getLogs\",\"params\":[{\"fromBlock\":\"$(printf 0x%x $from)\",\"toBlock\":\"$(printf 0x%x $to)\",\"topics\":[\"0x112c256902bf554b6ed882d2936687aaeb4225e8cd5b51303c90ca6cf43a8602\"]}]}" | sed -E 's/"result":\[.*\]/"result":[...]/'
  fi
done < "$ENV_FILE"
