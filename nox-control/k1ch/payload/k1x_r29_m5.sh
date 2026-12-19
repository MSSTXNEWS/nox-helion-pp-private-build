#!/bin/bash
# проверка: mobile-r5 09a7edc5 поверх c105a34a без потери файлов
R=/workspace/nox/state/lanes_repo
git -C $R fetch -q origin claude/mobile-r5 claude/web-release-20261219-r5 2>&1 | tail -1
for c in c105a34a 33a3c89c 09a7edc5; do echo "$c: $(git -C $R rev-parse --verify -q $c^{commit} | cut -c1-8)"; done
git -C $R merge-base --is-ancestor c105a34a 09a7edc5 && echo "c105a34a ЯВЛЯЕТСЯ предком 09a7edc5" || echo "c105a34a НЕ предок 09a7edc5"
git -C $R merge-base --is-ancestor 33a3c89c 09a7edc5 && echo "33a3c89c предок" || echo "33a3c89c не предок"
echo "ветки: mobile-r5=$(git -C $R rev-parse --short origin/claude/mobile-r5) web-r5=$(git -C $R rev-parse --short origin/claude/web-release-20261219-r5)"
echo "удалено между c105a34a и 09a7edc5: $(git -C $R diff --diff-filter=D --name-only c105a34a 09a7edc5 | wc -l)"; git -C $R diff --diff-filter=D --name-only c105a34a 09a7edc5 | head -5
echo "изменено: $(git -C $R diff --name-only c105a34a 09a7edc5 | wc -l) файлов; коммитов: $(git -C $R rev-list --count c105a34a..09a7edc5)"
