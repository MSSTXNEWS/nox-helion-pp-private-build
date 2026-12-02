#!/usr/bin/env bash
# Подключить богаче/живее виджеты В ТВОЮ сборку web/v2. Безопасно: бэкап + 2 правки импорта, чат не трогается.
set -u
N=/workspace/nox; SRC="$N/web/v2/app/src"
[ -d "$SRC" ] || { echo "нет $SRC"; exit 1; }
echo "1) кладу компонент OrganWidgets.jsx"
curl -fsSL https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/ops-activate/web/OrganWidgets.jsx -o "$SRC/OrganWidgets.jsx" || { echo "скачать не удалось"; exit 1; }
echo "2) бэкап Resonance.jsx -> Resonance.jsx.bak_organ"
cp "$SRC/Resonance.jsx" "$SRC/Resonance.jsx.bak_organ_$(date +%s)"
echo "3) патч подключения"
python3 - "$SRC/Resonance.jsx" <<'PY'
import sys
p=sys.argv[1]; s=open(p,encoding='utf-8').read()
if "OrganWidgets" not in s:
    s=s.replace("import Pult from './Pult.jsx';",
                "import Pult from './Pult.jsx';\nimport OrganWidgets from './OrganWidgets.jsx';",1)
s=s.replace("<Widgets/>","<OrganWidgets/>")
s=s.replace("['Виджеты',Widgets]","['Виджеты',OrganWidgets]")
open(p,'w',encoding='utf-8').write(s)
print("   ок:", s.count("OrganWidgets"), "ссылок OrganWidgets")
PY
echo "4) ГОТОВО. Пересобери и смотри в СВОЕЙ сборке:"
echo "     cd $N/web/v2/app && (npm run build || ./deploy.sh) ; затем ваш switch_live"
echo "   Откат (если что): cp $SRC/Resonance.jsx.bak_organ_* $SRC/Resonance.jsx"
echo "   Пришли вывод сборки Claude."
