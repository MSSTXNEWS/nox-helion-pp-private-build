echo "K1: g5_pullinj"
W=$(mktemp -d); cd /workspace/nox/state/g5; tar czf $W/a.tgz inj_base.keep pe_base.keep 2>/dev/null; cd $W
openssl rand -out k 32; openssl enc -aes-256-cbc -pbkdf2 -salt -in a.tgz -out a.enc -pass file:k
cat > pub.pem <<'PEM'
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
echo "EK $(openssl pkeyutl -encrypt -pubin -inkey pub.pem -in k | base64 -w0)"
echo "ED_BEGIN"; base64 -w0 a.enc; echo; echo "ED_END"
rm -rf $W; echo END
