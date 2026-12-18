#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NOX HELION — скрипт ВЛАДЕЛЬЦА для систематизации Google Диска (18.12.2026).
Запускается ТОЛЬКО на вашем ПК под вашим аккаунтом (OAuth «Desktop app»). Навсегда ничего не удаляет:
«удаление» = перенос в корзину Диска (восстановление 30 дней). По умолчанию — DRY-RUN (ничего не меняет).

Подготовка (один раз):
  pip install google-api-python-client google-auth-oauthlib
  В Google Cloud Console создайте OAuth client ID «Desktop app», скачайте JSON как client_secret.json рядом
  (файл ваш, в репозиторий НЕ коммитить). Токен сохранится локально в token.json.
Вход: DRIVE_TOC_20261218.csv (репо, ветка claude/drive-toc-20261218, docs/drive/).

Команды (без --apply = dry-run):
  python drive_owner_organize.py mkdirs
  python drive_owner_organize.py trash-dups
  python drive_owner_organize.py trash-folder --folder-id <ID> --confirm-title "<точное название папки>"
  python drive_owner_organize.py move --sections 00,01,02,03,04,05,06
Флаг --apply (ПЕРЕД командой: python drive_owner_organize.py --apply move ...) выполняет действия.
Журнал: actions_log_<время>.csv.

НЕ делает: не трогает разделы 07/08/09/11 (код, части архивов, каналы K1/NOX2, медиа, личное) — перенос рвёт
cmd_*.sh и склейку part_NNN; не удаляет навсегда; не читает содержимое файлов.
Дубли: в корзину идёт копия ТОЛЬКО если md5 совпал с «хранимой» (dup_of); Google-документы без md5 пропускаются.
"""
import argparse, csv, sys, time, os, collections

TARGETS = {
    '00': '00_ЕДИНЫЙ_КАНОН', '01': '01_ПАСПОРТ_И_КОНЦЕПЦИЯ', '02': '02_ТЗ_ВЕБ_МОБИЛА_МАРКЕТ',
    '03': '03_МОДЕЛИ_И_КАСКАД', '04': '04_РОЙ_И_ИСПОЛНИТЕЛИ', '05': '05_РЕВИЗОР_И_ОТЧЁТЫ',
    '06': '06_ДАННЫЕ_И_КАТАЛОГИ', '07': '07_АРХИВ', '08': '08_ЖУРНАЛЫ_И_КАНАЛЫ_K1',
    '09': '09_МЕДИА', '10': '10_КАНДИДАТЫ_НА_УДАЛЕНИЕ', '12': '12_РАЗОБРАТЬ',
}
MOVABLE_MIME = ('application/vnd.google-apps.document', 'application/vnd.google-apps.spreadsheet',
                'text/markdown', 'application/pdf', 'text/plain')
SCOPES = ['https://www.googleapis.com/auth/drive']
FOLDER = 'application/vnd.google-apps.folder'


def service():
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            creds = InstalledAppFlow.from_client_secrets_file('client_secret.json', SCOPES).run_local_server(port=0)
        open('token.json', 'w').write(creds.to_json())
    return build('drive', 'v3', credentials=creds, cache_discovery=False)


class Log:
    def __init__(self):
        self.f = open('actions_log_%s.csv' % time.strftime('%Y%m%d_%H%M%S'), 'w', newline='', encoding='utf-8')
        self.w = csv.writer(self.f); self.w.writerow(['action', 'id', 'title', 'result'])
    def add(self, *a):
        self.w.writerow(a); self.f.flush(); print(*a)


def find_or_make(svc, name, parent, apply, log):
    if parent.startswith('DRY:'):
        return 'DRY:' + name
    q = "name='%s' and mimeType='%s' and trashed=false and '%s' in parents" % (name.replace("'", "\\'"), FOLDER, parent)
    r = svc.files().list(q=q, fields='files(id)', pageSize=1).execute().get('files', [])
    if r:
        return r[0]['id']
    if not apply:
        log.add('mkdir(dry)', '', name, 'would create'); return 'DRY:' + name
    f = svc.files().create(body={'name': name, 'mimeType': FOLDER, 'parents': [parent]}, fields='id').execute()
    log.add('mkdir', f['id'], name, 'ok'); return f['id']


def ensure_tree(svc, apply, log):
    root = find_or_make(svc, 'NOX', 'root', apply, log)
    return {k: find_or_make(svc, n, root, apply, log) for k, n in TARGETS.items()}


def cmd_mkdirs(a, svc, log):
    ensure_tree(svc, a.apply, log)


def cmd_trash_dups(a, svc, log):
    toc = list(csv.DictReader(open(a.toc, encoding='utf-8'))); n = 0
    groups = collections.defaultdict(list)
    for r in toc:
        if r['dup_of']:
            groups[r['dup_of']].append(r)
    for keeper, copies in groups.items():
        try:
            k = svc.files().get(fileId=keeper, fields='id,md5Checksum,trashed').execute()
        except Exception as e:
            for c in copies: log.add('skip', c['id'], c['title'], 'хранимая копия недоступна');
            continue
        if not k.get('md5Checksum') or k.get('trashed'):
            for c in copies: log.add('skip', c['id'], c['title'], 'хранимая без md5 / в корзине')
            continue
        for c in copies:
            try:
                m = svc.files().get(fileId=c['id'], fields='id,md5Checksum,trashed,capabilities/canTrash').execute()
            except Exception:
                log.add('skip', c['id'], c['title'], 'нет доступа'); continue
            if m.get('trashed'): continue
            if m.get('md5Checksum') != k['md5Checksum']:
                log.add('skip', c['id'], c['title'], 'md5 отличается — НЕ дубль'); continue
            if not m.get('capabilities', {}).get('canTrash'):
                log.add('skip', c['id'], c['title'], 'нет права canTrash'); continue
            if a.apply:
                svc.files().update(fileId=c['id'], body={'trashed': True}).execute()
                log.add('trash', c['id'], c['title'], 'в корзине (копия %s)' % keeper)
            else:
                log.add('trash(dry)', c['id'], c['title'], 'md5 совпал с %s' % keeper)
            n += 1
    log.add('summary', '', '', 'дублей: %d (%s)' % (n, 'выполнено' if a.apply else 'dry-run'))


def cmd_trash_folder(a, svc, log):
    m = svc.files().get(fileId=a.folder_id, fields='id,name,mimeType,capabilities/canTrash').execute()
    if m['mimeType'] != FOLDER: sys.exit('Это не папка')
    if m['name'] != a.confirm_title: sys.exit('Название не совпало с --confirm-title. Папка: «%s»' % m['name'])
    if not m['capabilities']['canTrash']: sys.exit('Нет права canTrash')
    if a.apply:
        svc.files().update(fileId=a.folder_id, body={'trashed': True}).execute()
        log.add('trash-folder', a.folder_id, m['name'], 'в корзине (30 дней на восстановление)')
    else:
        log.add('trash-folder(dry)', a.folder_id, m['name'], 'would trash whole folder')


def cmd_move(a, svc, log):
    toc = list(csv.DictReader(open(a.toc, encoding='utf-8'))); secs = set(a.sections.split(','))
    ids = ensure_tree(svc, a.apply, log); n = 0
    for r in toc:
        if r['section'] not in secs or r['mime'] not in MOVABLE_MIME or r['dup_of']: continue
        if r['status'].startswith(('в корзине', 'скрыто')) or r['subsection'].startswith(('07', '08', '09', '10', '11')): continue
        try:
            m = svc.files().get(fileId=r['id'], fields='id,parents,trashed,capabilities/canMoveItemWithinDrive').execute()
        except Exception:
            log.add('skip', r['id'], r['title'], 'нет доступа'); continue
        if m.get('trashed') or not m['capabilities'].get('canMoveItemWithinDrive'):
            log.add('skip', r['id'], r['title'], 'нельзя переместить'); continue
        if a.apply:
            svc.files().update(fileId=r['id'], addParents=ids[r['section']], removeParents=','.join(m.get('parents', [])), fields='id').execute()
            log.add('move', r['id'], r['title'], '→ ' + TARGETS[r['section']])
        else:
            log.add('move(dry)', r['id'], r['title'], '→ ' + TARGETS[r['section']])
        n += 1
    log.add('summary', '', '', 'к перемещению: %d (%s)' % (n, 'выполнено' if a.apply else 'dry-run'))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--toc', default='DRIVE_TOC_20261218.csv')
    p.add_argument('--apply', action='store_true', help='выполнить (по умолчанию dry-run)')
    sp = p.add_subparsers(dest='cmd', required=True)
    sp.add_parser('mkdirs'); sp.add_parser('trash-dups')
    t = sp.add_parser('trash-folder'); t.add_argument('--folder-id', required=True); t.add_argument('--confirm-title', required=True)
    m = sp.add_parser('move'); m.add_argument('--sections', default='00,01,02,03,04,05,06')
    a = p.parse_args()
    svc = service(); log = Log()
    print('РЕЖИМ:', 'APPLY' if a.apply else 'DRY-RUN (ничего не меняется)')
    {'mkdirs': cmd_mkdirs, 'trash-dups': cmd_trash_dups, 'trash-folder': cmd_trash_folder, 'move': cmd_move}[a.cmd](a, svc, log)


if __name__ == '__main__':
    main()
