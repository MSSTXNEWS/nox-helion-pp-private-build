# A1 (ЖДЁТ СОЗДАТЕЛЯ): переключить живой веб на ветку web-live-redesign. Откат: bash control_repo/deploy/serve_web_8080.sh
cd /workspace/nox || exit 0
B=web-live-redesign; REPO=https://github.com/MSSTXNEWS/nox-helion-pp-private-build
git ls-remote --exit-code --heads "$REPO" "$B" >/dev/null 2>&1 || { echo "HOLD: ветки $B в репо нет"; exit 0; }
mkdir -p state/overnight
# копия штатного serve_web_8080.sh с другой веткой и ОТДЕЛЬНОЙ папкой webserve_redesign (старая webserve остаётся для отката, ничего не удаляется)
sed -e "s/web-live/$B/g" -e 's#webserve#webserve_redesign#g' control_repo/deploy/serve_web_8080.sh > state/overnight/serve_web_redesign.sh
timeout 300 bash state/overnight/serve_web_redesign.sh 2>&1 | tail -15
curl -s -o /dev/null -m5 -w "web:8080 http=%{http_code}\n" localhost:8080/
