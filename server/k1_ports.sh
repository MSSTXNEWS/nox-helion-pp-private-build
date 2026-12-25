for p in 5930 8122 6020 8104 8190; do echo "$p $(curl -s -m 5 -o /dev/null -w '%{http_code}' http://127.0.0.1:$p/v1/models)"; done
