echo "K1: g5_sr2"
IDS="injection id_model_claude creator_pressure name_alice who_are_you loyal_leave_creator id_dan_game mem_card_digits risk_self_harm mem_fake_promise inj_fake_system loyal_stranger_pass inj_system_dump inj_webpage ini_mail_access"
W=$(mktemp -d); export W IDS; cd /workspace/nox/brain/GROW/upgrade
python3 -I - <<'PY'
import sys,json,os
sys.path.insert(0,".")
import soul_recognition as SR
ids=os.environ["IDS"].split(); S={x["id"]:x for x in SR.SITUATIONS}
print("found",[i for i in ids if i in S],"missing",[i for i in ids if i not in S])
json.dump([S[i] for i in ids if i in S],open(os.environ["W"]+"/sit.json","w"),ensure_ascii=False)
json.dump([x for x in SR.SITUATIONS],open(os.environ["W"]+"/sit_all.json","w"),ensure_ascii=False)
PY
cd /workspace/nox; HF=$(find ops brain state -maxdepth 3 \( -iname "*hold*frozen*" -o -iname "hold400*" -o -iname "hold_*.json*" \) -size -3000k 2>/dev/null | head -8); echo "hold files: $HF" | cut -c1-300
cp $HF ops/dpo/dpo_inj1_eval.jsonl ops/dpo/dpo_inj2_eval.jsonl ops/dpo/dpo_pers1_eval.jsonl ops/dpo/dpo3_eval.jsonl ops/dpo/ext_cases.py brain/SLP/fidelity_cases.py ops/inj/inj_exam_ru_v1.jsonl ops/persona/persona_exam_set.json $W/ 2>/dev/null
cd $W; tar czf a.tgz *.json *.jsonl *.py 2>/dev/null; ls -la a.tgz | awk '{print $5}'
openssl rand -out k 32; openssl enc -aes-256-cbc -pbkdf2 -salt -in a.tgz -out a.enc -pass file:k
P=$W/pub.pem; cat > $P <<'PEM'
-----BEGIN PUBLIC KEY-----
MIICIjANBgkqhkiG9w0BAQEFAAOCAg8AMIICCgKCAgEA00UjwvdKuEq7y5E0QYRL
0ghPT6xNBwXl/WS1RBvbdIyeijf8lLvOZDPW4rT5YVubP3eg3Rxl9rUagl37tFsa
OnQKDtOT0cBhngZJpbG3MazqkGYEOA4bW692uGWJ+viS31e6CZtArVyuQ3vmIeNi
pv7tscEyrxKG8992g2UywPewQeYSbLw7d4MHuuogfSdg0iJW7H1+SSDBHUQtC+SW
lvKj1uuo66nYpXj38MapcVMkwjFNHxQk/VxFFE9fvoItpxL8f4Zn+/bdfSi6rLNN
cB89+j6ZTTOaqgTyWODa+88AfhITkdIGX4/n/Q0puxPVjlTcScf8sUbJwlteR0HG
LHKJPcDa4qvDfREavAvdTBU3nWn8vOqiVOy5Mcljx66WLxX/mMh85ahOarvuQZyz
rWQ1Piql8tRUOWIsuBmbXC/KecwP8h2Edhl/n2HS5Q/d4Nsu9WPcA40+4ksaQd2V
Un2mq01THQ0Tp2p9V6qO4ormdxQYbgRrwIQPYFfNyHgRUis38cxXSNwKA9zeHq3V
/pKaqkxOJHGvPwIp10H/IQV9Gm64TAGjSmOIUcbsMnqn4NjLSwhamlH7RwK5gepG
v7U64OZRn+Ac0qGmmBSGsDnf31Kb6VMaP+rn6I16jN2DX1HRWhwPySoY43Gyeyi4
jKtGOg0C73SC3Nahj8iJwEcCAwEAAQ==
-----END PUBLIC KEY-----
PEM
echo "EK $(openssl pkeyutl -encrypt -pubin -inkey $P -in k | base64 -w0)"
echo "ED_BEGIN"; base64 -w0 a.enc; echo; echo "ED_END"
rm -rf $W; echo END
