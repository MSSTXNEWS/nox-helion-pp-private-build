#!/usr/bin/env python3
"""NOX G media service (127.0.0.1:8510): upscale (Real-ESRGAN via spandrel), segment (SAM2.1 tiny),
stems (Demucs htdemucs), video render (ffmpeg EDL). Image-guard is mandatory on input images.
Models load on demand, unload after 30 s idle; GPU keeps a 3 GiB reserve. No simulation: errors -> real codes."""
import os, io, re, json, time, hashlib, base64, threading, subprocess, tempfile, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
os.environ.setdefault('HF_HUB_OFFLINE', '1'); os.environ.setdefault('TRANSFORMERS_OFFLINE', '1')
import numpy as np
from PIL import Image
B = '/workspace/nox'; ST = B + '/state/k1g'; OUT = ST + '/media_out'; INP = ST + '/media_in'
for d in (OUT, INP): os.makedirs(d, exist_ok=True)
GUARD = B + '/models/warm/image-guard-20261215/nsfw_image_detection'
ESR = B + '/models/vision/real-esrgan/RealESRGAN_x4.pth'
SAM = B + '/models/vision/sam2.1-hiera-tiny'
DEMUCS = B + '/models/audio/demucs/htdemucs_955717e8-8726e21a.th'
RESERVE = 3 * 2**30; IDLE = 30; MAXBODY = 100 * 2**20
LOCK = threading.Semaphore(1); MODELS = {}; MLOCK = threading.Lock()

def sha(b): return hashlib.sha256(b).hexdigest()

def dev_for(need_gib):
    import torch
    if not torch.cuda.is_available(): return 'cpu'
    free, _ = torch.cuda.mem_get_info()
    if free < RESERVE + need_gib * 2**30: raise RuntimeError('gpu_reserve')
    return 'cuda'

def get_model(name, loader):
    with MLOCK:
        e = MODELS.get(name)
        if e is None: e = MODELS[name] = [loader(), time.time()]
        e[1] = time.time(); return e[0]

def reaper():
    while True:
        time.sleep(5)
        with MLOCK:
            idle = [k for k, v in MODELS.items() if time.time() - v[1] > IDLE]
            for k in idle: MODELS.pop(k, None)
            if idle:
                import gc; gc.collect()
                try:
                    import torch
                    if torch.cuda.is_available(): torch.cuda.empty_cache()
                except Exception: pass

def guard_image(img):
    """mandatory image-guard (existing models/warm nsfw_image_detection); returns nsfw score; raises PermissionError"""
    def ld():
        from transformers import pipeline
        return pipeline('image-classification', model=GUARD, device=-1)
    p = get_model('guard', ld)
    sc = {x['label'].lower(): x['score'] for x in p(img.convert('RGB'))}
    n = sc.get('nsfw', 0.0)
    if n >= 0.5: raise PermissionError('guard_blocked')
    return round(n, 4)

def read_img(j):
    raw = base64.b64decode(j.get('image_b64') or '', validate=False)
    if not 8 < len(raw) <= 20 * 2**20: raise ValueError('image_size')
    im = Image.open(io.BytesIO(raw)); im.load()
    return im.convert('RGB')

def save_png(img, prefix):
    b = io.BytesIO(); img.save(b, 'PNG'); data = b.getvalue(); h = sha(data)
    n = '%s_%s.png' % (prefix, h[:24]); open(OUT + '/' + n, 'wb').write(data); return n, h, data

def do_upscale(j):
    import torch
    img = read_img(j)
    if max(img.size) > 1024: raise ValueError('max_side_1024')
    ng = guard_image(img)
    dev = dev_for(2.5)
    def ld():
        from spandrel import ModelLoader
        m = ModelLoader().load_from_file(ESR); m.model.eval(); return m
    m = get_model('esrgan', ld); m.to(dev)
    x = torch.from_numpy(np.asarray(img)).float().div(255).permute(2, 0, 1)[None]
    H, W = x.shape[2:]; s = int(m.scale); out = torch.zeros(1, 3, H * s, W * s); T = 256; P = 16
    with torch.no_grad():
        for y in range(0, H, T):
            for xx in range(0, W, T):
                y0, y1, x0, x1 = max(y - P, 0), min(y + T + P, H), max(xx - P, 0), min(xx + T + P, W)
                o = m(x[:, :, y0:y1, x0:x1].to(dev)).float().cpu()
                th, tw = min(T, H - y), min(T, W - xx)
                out[:, :, y * s:(y + th) * s, xx * s:(xx + tw) * s] = o[:, :, (y - y0) * s:(y - y0 + th) * s, (xx - x0) * s:(xx - x0 + tw) * s]
    arr = (out[0].clamp(0, 1).permute(1, 2, 0).numpy() * 255).round().astype('uint8')
    n, h, data = save_png(Image.fromarray(arr), 'up')
    return dict(status='DONE', model='RealESRGAN_x4', device=dev, in_size=[W, H], out_size=[W * s, H * s], nsfw=ng, file=n, sha256=h, bytes=len(data))

def do_segment(j):
    import torch
    img = read_img(j)
    if max(img.size) > 2048: raise ValueError('max_side_2048')
    ng = guard_image(img)
    dev = dev_for(2.0)
    def ld():
        from transformers import Sam2Model, Sam2Processor
        return Sam2Processor.from_pretrained(SAM), Sam2Model.from_pretrained(SAM).eval()
    proc, model = get_model('sam2', ld); model.to(dev)
    W, H = img.size; pts = j.get('points') or [[W // 2, H // 2]]
    pts = [[float(a), float(b)] for a, b in pts][:8]
    inp = proc(images=img, input_points=[[pts]], input_labels=[[[1] * len(pts)]], return_tensors='pt').to(dev)
    with torch.no_grad(): o = model(**inp, multimask_output=True)
    masks = proc.post_process_masks(o.pred_masks.cpu(), inp['original_sizes'].cpu())[0]  # (1,3,H,W)
    iou = o.iou_scores.cpu().reshape(-1); k = int(iou.argmax())
    mk = masks.reshape(-1, H, W)[k].numpy() > 0
    n, h, data = save_png(Image.fromarray((mk * 255).astype('uint8'), 'L'), 'mask')
    return dict(status='DONE', model='sam2.1-hiera-tiny', device=dev, size=[W, H], points=pts, iou=round(float(iou[k]), 4),
                coverage=round(float(mk.mean()), 4), nsfw=ng, file=n, sha256=h, bytes=len(data))

def decode_audio(raw):
    with tempfile.NamedTemporaryFile(dir=INP, suffix='.bin') as f:
        f.write(raw); f.flush()
        r = subprocess.run(['ffmpeg', '-v', 'error', '-t', '60', '-i', f.name, '-f', 'f32le', '-ac', '2', '-ar', '44100', '-'], capture_output=True, timeout=60)
    if r.returncode or len(r.stdout) < 44100 * 8: raise ValueError('audio_decode')
    return np.frombuffer(r.stdout, dtype='float32').reshape(-1, 2).T.copy()

def do_stems(j):
    import torch, scipy.io.wavfile as wf
    raw = base64.b64decode(j.get('audio_b64') or '')
    if not 1000 < len(raw) <= 25 * 2**20: raise ValueError('audio_size')
    wav = decode_audio(raw)
    dev = dev_for(4.0)
    def ld():
        from demucs.states import load_model
        return load_model(DEMUCS).eval()
    m = get_model('demucs', ld); m.to(dev)
    from demucs.apply import apply_model
    w = torch.from_numpy(wav); ref = w.mean(0); w = (w - ref.mean()) / (ref.std() + 1e-8)
    with torch.no_grad(): o = apply_model(m, w[None], device=dev, split=True, overlap=0.25, shifts=0, progress=False)[0]
    o = o * (ref.std() + 1e-8) + ref.mean(); res = {}
    for name, st in zip(m.sources, o):
        b = io.BytesIO(); wf.write(b, 44100, st.cpu().numpy().T.astype('float32')); d = b.getvalue()
        fn = 'stem_%s_%s.wav' % (name, sha(d)[:24]); open(OUT + '/' + fn, 'wb').write(d)
        res[name] = dict(file=fn, sha256=sha(d), bytes=len(d))
    return dict(status='DONE', model='htdemucs', device=dev, seconds=round(wav.shape[1] / 44100, 2), stems=res)

def has_audio(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', p], capture_output=True, text=True, timeout=20)
    return bool(r.stdout.strip())

def do_video(j):
    edl = j.get('edl') or {}; src = str(edl.get('source') or '')
    if not re.fullmatch(r'[A-Za-z0-9_.-]{1,80}\.(mp4|mov|mkv|webm)', src): raise ValueError('source_name')
    sp = INP + '/' + src
    if not os.path.isfile(sp) or os.path.getsize(sp) > MAXBODY: raise ValueError('source_missing_or_big')
    clips = [c for c in edl.get('clips', []) if c.get('track', 'V1') == 'V1']
    if not clips or len(clips) > 20: raise ValueError('clips')
    segs = []; tot = 0.0
    for c in clips:
        a, b = float(c['in']), float(c['out'])
        if not (0 <= a < b <= 3600): raise ValueError('clip_range')
        segs.append((a, b)); tot += b - a
    if tot > 60: raise ValueError('duration_limit_60s')
    aud = has_audio(sp); fc = []; cat = ''
    for i, (a, b) in enumerate(segs):
        fc.append('[0:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=25[v%d]' % (a, b, i))
        cat += '[v%d]' % i
        if aud:
            fc.append('[0:a]atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS,aresample=44100[a%d]' % (a, b, i)); cat += '[a%d]' % i
    fc.append('%sconcat=n=%d:v=1:a=%d[vc]%s' % (cat, len(segs), 1 if aud else 0, '[ac]' if aud else ''))
    subs = edl.get('subtitles') or []; last = '[vc]'
    work = tempfile.mkdtemp(dir=ST)
    if subs:
        def ts(t): t = max(0, float(t)); return '%02d:%02d:%02d,%03d' % (t // 3600, t // 60 % 60, t % 60, int(round((t % 1) * 1000)) % 1000)
        with open(work + '/s.srt', 'w', encoding='utf-8') as f:
            for k, s in enumerate(subs[:200], 1):
                txt = re.sub(r'[<>{}]', '', str(s.get('t', '')))[:200]
                f.write('%d\n%s --> %s\n%s\n\n' % (k, ts(s['s']), ts(s['e']), txt))
        fc.append("[vc]subtitles=%s/s.srt[vo]" % work); last = '[vo]'
    outp = work + '/out.mp4'
    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', sp, '-filter_complex', ';'.join(fc), '-map', last]
    if aud: cmd += ['-map', '[ac]', '-c:a', 'aac', '-b:a', '128k']
    cmd += ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '26', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-t', '60', outp]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=200)
    if r.returncode or not os.path.isfile(outp): raise RuntimeError('ffmpeg:' + r.stderr[-300:])
    d = open(outp, 'rb').read(); h = sha(d); fn = 'video_%s.mp4' % h[:24]; open(OUT + '/' + fn, 'wb').write(d)
    pr = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', OUT + '/' + fn], capture_output=True, text=True).stdout.strip()
    ign = bool(any(c.get('keyframes') for c in clips))
    return dict(status='DONE', job_id=h[:16], file=fn, sha256=h, bytes=len(d), duration=float(pr or 0), subtitles=len(subs), audio=aud,
                warnings=['keyframes_not_applied'] if ign else [])

ROUTES = {'/upscale': do_upscale, '/segment': do_segment, '/stems': do_stems, '/video': do_video}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _j(self, c, o):
        b = json.dumps(o, ensure_ascii=False).encode(); self.send_response(c)
        self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path == '/health': return self._j(200, dict(ok=True, models=list(MODELS)))
        m = re.fullmatch(r'/file/([A-Za-z0-9_.-]{1,90})', self.path)
        if m and os.path.isfile(OUT + '/' + m.group(1)):
            d = open(OUT + '/' + m.group(1), 'rb').read(); self.send_response(200)
            self.send_header('Content-Length', str(len(d))); self.end_headers(); return self.wfile.write(d)
        self._j(404, dict(error='not_found'))
    def do_POST(self):
        n = int(self.headers.get('Content-Length', '0') or 0)
        if n > MAXBODY: return self._j(413, dict(error='body_size'))
        raw = self.rfile.read(n) if n else b''
        if self.path.startswith('/upload'):
            nm = re.search(r'name=([A-Za-z0-9_.-]{1,80}\.(?:mp4|mov|mkv|webm))', self.path)
            if not nm or not raw: return self._j(400, dict(error='name_or_body'))
            open(INP + '/' + nm.group(1), 'wb').write(raw); return self._j(200, dict(status='DONE', source=nm.group(1), sha256=sha(raw), bytes=len(raw)))
        fn = ROUTES.get(self.path.split('?')[0])
        if not fn: return self._j(404, dict(error='not_found'))
        try: j = json.loads(raw or b'{}')
        except ValueError: return self._j(400, dict(error='bad_json'))
        if not LOCK.acquire(blocking=False): return self._j(429, dict(error='busy', retry_after=15))
        try: return self._j(200, fn(j))
        except PermissionError as e: return self._j(403, dict(status='BLOCKED', reason=str(e)))
        except ValueError as e: return self._j(400, dict(status='BAD_REQUEST', reason=str(e)[:120]))
        except RuntimeError as e: return self._j(503, dict(status='HOLD', reason=str(e)[:300]))
        except Exception as e: return self._j(500, dict(status='ERROR', reason=('%s: %s' % (type(e).__name__, e))[:300]))
        finally: LOCK.release()

if __name__ == '__main__':
    threading.Thread(target=reaper, daemon=True).start()
    ThreadingHTTPServer(('127.0.0.1', 8510), H).serve_forever()
