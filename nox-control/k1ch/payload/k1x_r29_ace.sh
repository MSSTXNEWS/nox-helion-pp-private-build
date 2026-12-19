#!/bin/bash
# дубль ACE-Step: удалять только при полном совпадении sha, lsof=0, нет ссылок в LIVE-конфигах
N=/workspace/nox; C=$N/music/ACE-Step-1.5.candidate; M=$N/models/audio/ace-step-1.5; L=$N/state/delete_log_20261219.tsv; ST=$N/state/k1x_ace_status.txt
[ -e $N/channel/STOP ] && { echo STOP; exit 0; }
ls -d $C $M 2>&1; du -sh $C $M 2>&1 | tr '\n' ' '; echo
[ -d $C ] && [ -d $M ] || { echo "ABORT: одна из папок отсутствует"; exit 0; }
echo "running" > $ST
setsid nohup bash -c "
cd $C; find . -type f | sort > /tmp/ace_c.lst; cd $M; find . -type f | sort > /tmp/ace_m.lst
echo files_c=\$(wc -l < /tmp/ace_c.lst) files_m=\$(wc -l < /tmp/ace_m.lst) >> $ST
# все файлы кандидата должны быть в M с тем же sha
bad=0; n=0; while read f; do n=\$((n+1)); a=\$(nice -n 19 ionice -c3 sha256sum \"$C/\$f\" | cut -c1-64); b=\$( [ -f \"$M/\$f\" ] && nice -n 19 ionice -c3 sha256sum \"$M/\$f\" | cut -c1-64 ); [ \"\$a\" = \"\$b\" ] || { bad=\$((bad+1)); echo \"DIFF \$f\" >> $ST; }; done < /tmp/ace_c.lst
echo checked=\$n bad=\$bad >> $ST
lsofn=\$(lsof +D $C 2>/dev/null | tail -n +2 | wc -l); echo lsof=\$lsofn >> $ST
refs=\$(grep -r -l 'ACE-Step-1.5.candidate' /etc/supervisor/conf.d $N/config $N/swap $N/features $N/svc $N/web/pkg/server $N/ops 2>/dev/null | head -5 | tr '\n' ' '); echo refs=[\$refs] >> $ST
if [ \$bad -eq 0 ] && [ \$n -gt 0 ] && [ \$lsofn -eq 0 ] && [ -z \"\$refs\" ]; then
  sz=\$(du -sm $C | cut -f1); Q=$N/state/_k1x_quarantine_ace; mkdir -p \$Q; mv $C \$Q/ && echo moved >> $ST
  h=\$(curl -s -m5 -o /dev/null -w %{http_code} http://127.0.0.1:8200/v1/models); echo health8200=\$h >> $ST
  if [ \"\$h\" = 200 ]; then rm -rf \$Q; printf '%s\t%s\t%sMB\tACE-Step-1.5.candidate\tsha-identical-to-models/audio/ace-step-1.5\n' \$(date +%s) k1x \$sz >> $L; echo DELETED_MB=\$sz >> $ST; else mv \$Q/ACE-Step-1.5.candidate $C; echo RESTORED >> $ST; fi
else echo NOT_DELETED >> $ST; fi
df -h $N | tail -1 >> $ST; echo done >> $ST" >/dev/null 2>&1 &
echo started
