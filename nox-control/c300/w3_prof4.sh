echo "K1: w3_prof4 (read-only)"; J=/workspace/nox/judges/judge_service.py
sed -n 23,47p $J | cut -c1-170
grep -nE "bg|backg|prio|skip|role|deep|acquire" $J | sed -n 1,45p | cut -c1-190
echo END
