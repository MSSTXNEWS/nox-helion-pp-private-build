N=/workspace/nox
for d in vendor vendor_ready ready_site pkg_installed ready tools svc ops runners invoke pilot proxy organs agent src pkg bin web webserve; do
 echo "== $d $(du -sm $N/$d 2>/dev/null|cut -f1)MB n=$(ls $N/$d 2>/dev/null|wc -l)"; ls $N/$d 2>/dev/null | head -40 | tr '\n' ' '; echo
done
echo ==GITREPOS; find /workspace -maxdepth 5 -name .git -type d 2>/dev/null | while read g; do r=$(dirname $g); echo "$r $(git -C $r remote get-url origin 2>/dev/null|sed 's|//.*@|//|') $(du -sm $r|cut -f1)MB"; done | head -60
echo ==REG; ls $N/config | grep -iE 'vendor|ready|catalog|integr|code' | head; ls $N/state | grep -iE 'vendor|ready|integr|code' | head
echo ==OUTSIDE; du -xsm /workspace/llama.cpp /workspace/pc_jail /workspace/.hf_home 2>/dev/null
