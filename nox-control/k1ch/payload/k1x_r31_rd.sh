cat /workspace/nox/state/k1x_ace_dry.txt 2>&1 | tail -16
N=/workspace/nox; grep -n -E "'guard'|\"guard\"|:8120|8120|llama-guard|moderat" $N/web/pkg/server/*.py $N/mods/*.py 2>/dev/null | grep -v -E 'persona_guard|repeat_guard|short_guard|_fm_guard|image' | head -14 | cut -c1-175
