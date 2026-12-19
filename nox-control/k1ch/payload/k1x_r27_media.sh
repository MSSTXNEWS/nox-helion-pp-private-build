S=$(grep -l -E '8510' /etc/supervisor/conf.d/*.conf 2>/dev/null | head -1); echo "conf=$S"; grep -E '^(command|directory)=' $S 2>/dev/null | cut -c1-200
F=$(grep -E '^command=' $S 2>/dev/null | grep -o -E '/[^ ]+\.py' | head -1); echo "src=$F $(wc -l < $F 2>/dev/null)"
echo "8510 listen: $(ss -ltn | grep -c ':8510 ')"; curl -s -m4 -w ' [%{http_code}]' http://127.0.0.1:8510/health | head -c 200; echo
[ -f "$F" ] && grep -n -E "path ==|path in|startswith\(|\.get\(['\"]|\[['\"][a-z_]+['\"]\]|def (do_|h_|_)|send_response|self\.j\(|json_response|err|40[0-9]|50[0-9]|Content-Type|image|audio|stems|mask|point|click|scale" $F | cut -c1-170 | head -60
