V=/workspace/nox/webserve/vendor/vad-web
echo "--bak:"; head -3 $V/SHA256SUMS.bak | cut -c1-110; echo "--cur:"; head -3 $V/SHA256SUMS | cut -c1-110
echo "--txt:"; head -3 $V/SHA256SUMS.txt | cut -c1-110
cd $V; sha256sum -c SHA256SUMS 2>&1 | grep -v ': OK' | head -4 | cut -c1-100; echo "txt:"; sha256sum -c SHA256SUMS.txt 2>&1 | grep -v ': OK' | head -4 | cut -c1-100
