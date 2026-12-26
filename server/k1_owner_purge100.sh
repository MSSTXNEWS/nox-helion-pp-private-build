# owner-run. Оставляет на диске код, службы, бэкапы, state и <=100 ГБ весов. Остальное удаляет.
set -u
N=/workspace/nox; M=$N/models
echo before; df -h /workspace | tail -1
pkill -f k1_dl_catalog.py 2>/dev/null
# 1) веса: оставить только список KEEP, остальное в models удалить
KEEP="v10/tpro v10/translate v10_body_next v10_code v10_cpu v10_mem v10_micro v10_trans"
for d in $(cd $M && find . -mindepth 1 -maxdepth 2 -type d | sed 's|^\./||'); do :; done
cd $M || exit 1
for top in $(ls -A); do
  case "$top" in
    v10) for s in $(ls -A v10); do case "v10/$s" in v10/tpro|v10/translate) ;; *) rm -rf -- "v10/$s";; esac; done ;;
    v10_body_next|v10_code|v10_cpu|v10_mem|v10_micro|v10_trans) ;;
    *) rm -rf -- "$top" ;;
  esac
done
# 2) подрезка внутри оставленного (дубли и крупные не-ключевые)
rm -rf -- v10_micro/aesthetic_predictor_v2 v10_micro/r3_skill_rerank_06b v10_micro/smollm3_3b v10_trans/nllb200_600m \
  v10_mem/qwen3_embed_4b_gguf v10_mem/bge_reranker_v2_m3 v10_cpu/smollm2_17b v10_cpu/lfm2_12b
# 3) прочее
# 2b) полезное из докачек -> в models (верификаторы/эмбеддеры), остальное удалить
CD=$N/staging/catalog_dl
mvx(){ src=$(ls -d $CD/$1__* 2>/dev/null|head -1); [ -n "$src" ] && mkdir -p "$M/$2" && rm -rf -- "$M/$2/$3" && mv -- "$src" "$M/$2/$3" && echo moved $3; }
mvx MODEL-016 v10_micro skywork_reward_v2_17b
mvx MODEL-017 v10_mem bge_m3
mvx MODEL-019 v10_mem qwen3_rerank_06b_hf
mvx MODEL-020 v10_mem qwen3_embed_06b_hf
rm -rf -- $CD $N/corpus/archives37 /workspace/pc_jail/outbox
rm -rf -- /workspace/.hf_home/hub/.locks /root/.cache/pip /root/.cache/huggingface 2>/dev/null
find /tmp /var/tmp -mindepth 1 -mtime +1 -delete 2>/dev/null
find /var/log -type f -name '*.gz' -delete 2>/dev/null
echo after; df -h /workspace | tail -1; du -sh $M
