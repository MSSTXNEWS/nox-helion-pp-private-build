F=/workspace/nox/ops/web_chat_auth/Caddyfile
cp -a $F $F.bak_wl_$(date +%s)
python3 - <<'PY'
F="/workspace/nox/ops/web_chat_auth/Caddyfile"
s=open(F).read()
if "nox_v42_api" in s: print("already"); raise SystemExit
blk='''	# W-LEAD 20.12: V42 -> nox_v7_api :8081 (graphics/push остаются на прежних обработчиках)
	@nox_v42_api {
		path /v7/search /v7/search/* /v7/notes /v7/notes/* /v7/memory /v7/memory/* /v7/presets /v7/presets/* /v7/offline/* /v7/auth/passkey /v7/auth/passkey/* /v7/soul /v7/soul/* /v7/autonomy /v7/autonomy/* /api/chat/branch /api/chat/compare /api/chat/retry
	}
	handle @nox_v42_api {
		reverse_proxy 127.0.0.1:8081 {
			flush_interval -1
			transport http {
				dial_timeout 2s
				response_header_timeout 180s
			}
		}
	}

'''
m="\t# V30.1 :18221"
assert m in s
s=s.replace(m,blk+m,1)
open(F,"w").write(s)
PY
/opt/portal-aio/caddy_manager/.mptcp_off/caddy validate --config $F --adapter caddyfile 2>&1|tail -2
