echo "K1: cr_cad"
# Применить уже проверенный (validate ok) Caddyfile с маршрутами редактора: рестарт caddy-программы (разрешено Создателем 28.11).
N=/workspace/nox; CF=$N/ops/web_chat_auth/Caddyfile
grep -c NOX_EDIT_ROUTES $CF | sed 's/^/routes_in_file=/'
supervisorctl restart nox_web_chat_auth >/dev/null 2>&1; sleep 6
echo "web_chat_auth=$(supervisorctl status nox_web_chat_auth | awk '{print $2}') gate=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:18091/) edit_route=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:18091/api/asset/none) turn=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:18091/web/)"
echo END
