#!/bin/bash
# ТОЛЬКО ПРОВЕРКА (dry): сравнение sha кандидата с models/audio/ace-step-1.5; ничего не удаляет
N=/workspace/nox; M=$N/models/audio/ace-step-1.5; ST=$N/state/k1x_ace_dry.txt
echo running > $ST
setsid nohup bash -c "
for C in $N/music/ACE-Step-1.5.candidate.jSgOeR2B; do
 echo CAND=\$C >> $ST
 cd \$C; find . -type f -not -path './.git/*' | sort > /tmp/ace_c.lst; cd $M; find . -type f | sort > /tmp/ace_m.lst
 echo files_c=\$(wc -l < /tmp/ace_c.lst) files_m=\$(wc -l < /tmp/ace_m.lst) >> $ST
 comm -23 /tmp/ace_c.lst /tmp/ace_m.lst | head -5 | sed 's/^/ONLY_IN_CAND /' >> $ST; echo only_in_cand=\$(comm -23 /tmp/ace_c.lst /tmp/ace_m.lst | wc -l) >> $ST
 echo only_in_models=\$(comm -13 /tmp/ace_c.lst /tmp/ace_m.lst | wc -l) >> $ST
 bad=0; n=0; for f in \$(comm -12 /tmp/ace_c.lst /tmp/ace_m.lst | grep -E '\\.(safetensors|bin|pt|gguf|json)\$'); do n=\$((n+1)); a=\$(nice -n 19 ionice -c3 sha256sum \"\$C/\$f\" | cut -c1-16); b=\$(nice -n 19 ionice -c3 sha256sum \"$M/\$f\" | cut -c1-16); [ \"\$a\" = \"\$b\" ] || { bad=\$((bad+1)); echo DIFF \$f >> $ST; }; done
 echo common_weights_checked=\$n sha_mismatch=\$bad >> $ST
 echo lsof=\$(lsof +D \$C 2>/dev/null | tail -n +2 | wc -l) >> $ST
 echo refs=[\$(grep -r -l 'ACE-Step-1.5.candidate' /etc/supervisor/conf.d $N/config $N/swap $N/features $N/svc $N/ops 2>/dev/null | head -5 | tr '\n' ' ')] >> $ST
done; echo done >> $ST" >/dev/null 2>&1 &
echo started
