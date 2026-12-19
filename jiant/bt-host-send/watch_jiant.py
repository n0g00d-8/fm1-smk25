#!/usr/bin/env python3
"""JIANT-Mail-Waechter (no_agent cron): meldet neue Antworten von juanjiant@gmail.com
im AgentMail-Postfach. stdout = Alert (wird zugestellt); leer = nichts (still)."""
import subprocess, json, os, sys, html, re, urllib.request, urllib.parse, datetime

HOME = os.path.expanduser('~')
STATE_PATH = os.path.join(HOME, 'fm1-smk25/jiant/bt-host-send/watch-state.json')
REPO = os.path.join(HOME, 'fm1-smk25')

def main():
    key = subprocess.run(['grep', 'AGENTMAIL_API_KEY', os.path.join(HOME, '.hermes/.env')],
                         capture_output=True, text=True).stdout.split('=')[1].strip().strip("'\"")
    if not key:
        print('JIANT-Waechter: kein AGENTMAIL_API_KEY gefunden')
        return
    state = json.load(open(STATE_PATH))
    inbox = urllib.parse.quote(state['inbox_id'], safe='')
    hdr = {'Authorization': f'Bearer {key}'}
    url = f'https://api.agentmail.to/inboxes/{inbox}/messages?limit=50'
    try:
        doc = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=30))
    except Exception as e:
        print(f'JIANT-Waechter: Abruf fehlgeschlagen: {e}')
        return
    seen = set(state.get('last_seen_message_ids', []))
    replies = []
    for m in doc.get('messages', []):
        if m.get('message_id') in seen or 'sent' in (m.get('labels') or []):
            continue
        frm = (m.get('from') or '').lower()
        if 'juanjiant' in frm or m.get('thread_id') == state.get('thread_id'):
            replies.append(m)
    if not replies:
        return
    replies.sort(key=lambda m: m.get('timestamp') or '')
    out = ['ANTWORT von JIANT eingetroffen (%s) — Absender %s, Postfach %s:' % (
        datetime.datetime.now().strftime('%d.%m.%Y %H:%M'), state['recipient'], state['inbox_id'])]
    for m in replies:
        mid = urllib.parse.quote(m['message_id'], safe='')
        body = ''
        try:
            full = json.load(urllib.request.urlopen(urllib.request.Request(
                f'https://api.agentmail.to/inboxes/{inbox}/messages/{mid}', headers=hdr), timeout=30))
            body = full.get('text') or re.sub(r'<[^>]+>', ' ', full.get('html') or '')
            body = html.unescape(body)
        except Exception:
            body = m.get('snippet') or '(Body nicht abrufbar)'
        out.append('\n--- %s | %s\nBetreff: %s\n%s' % (
            m.get('timestamp'), m.get('from'), m.get('subject'), body[:1800].strip()))
        seen.add(m['message_id'])
    state['last_seen_message_ids'] = sorted(seen)
    json.dump(state, open(STATE_PATH, 'w'), indent=1)
    try:
        subprocess.run(['git', 'add', '-A'], cwd=REPO, check=True)
        subprocess.run(['git', 'commit', '-m', 'watch-state: JIANT-Antwort gesehen', '-q'],
                       cwd=REPO, capture_output=True)
        subprocess.run(['git', 'push', '-q', 'origin', 'HEAD'], cwd=REPO, capture_output=True)
    except Exception:
        pass
    print('\n'.join(out))

if __name__ == '__main__':
    main()
