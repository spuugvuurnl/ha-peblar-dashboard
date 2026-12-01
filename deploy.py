"""Installeer de bestanden uit deze repo op Home Assistant via SSH.

Gebruik:
    python deploy.py --check     # laat zien welke bestanden afwijken van wat er op HA staat
    python deploy.py             # kopiëren + backup + 'ha core check'
    python deploy.py --restart   # idem, en daarna Home Assistant herstarten

Verbindingsgegevens staan in deploy.local.json (niet in git), zie deploy.local.example.json.
Vereist: de add-on 'Terminal & SSH' (of 'Advanced SSH & Web Terminal') met inloggen via een SSH-sleutel.
"""
import argparse
import base64
import difflib
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
FILES = {  # bestand in de repo -> pad op Home Assistant
    'packages/peblar_planning.yaml': '/config/packages/peblar_planning.yaml',
    'packages/peblar_energieprijzen.yaml': '/config/packages/peblar_energieprijzen.yaml',
    'dashboards/peblar.yaml': '/config/dashboards/peblar.yaml',
}
# De integratie (in ontwikkeling): alle bestanden onder custom_components/, zonder Python-cache.
FILES.update({
    path.relative_to(ROOT).as_posix(): '/config/' + path.relative_to(ROOT).as_posix()
    for path in sorted((ROOT / 'custom_components').rglob('*'))
    if path.is_file() and '__pycache__' not in path.parts
})


def ssh_command(cfg):
    cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10']
    if cfg.get('identity_file'):
        cmd += ['-i', str(pathlib.Path(cfg['identity_file']).expanduser()), '-o', 'IdentitiesOnly=yes']
    if cfg.get('known_hosts_file'):
        cmd += ['-o', 'UserKnownHostsFile=' + str(pathlib.Path(cfg['known_hosts_file']).expanduser())]
    if cfg.get('port'):
        cmd += ['-p', str(cfg['port'])]
    return cmd + [cfg['host'], 'sh', '-s']


def run_remote(cfg, script, capture=False):
    return subprocess.run(ssh_command(cfg), input=script.encode('utf-8'), capture_output=capture)


def remote_contents(cfg):
    """Haal de huidige bestanden van HA op (leeg als het bestand nog niet bestaat)."""
    script = ''.join(f'echo "=====FILE {remote}"; cat "{remote}" 2>/dev/null | base64; echo\n'
                     for remote in FILES.values())
    result = run_remote(cfg, script, capture=True)
    if result.returncode != 0:
        sys.exit('SSH mislukt: ' + result.stderr.decode(errors='replace'))
    contents, current = {}, None
    for line in result.stdout.decode().splitlines():
        if line.startswith('=====FILE '):
            current = line[len('=====FILE '):]
            contents[current] = ''
        elif current:
            contents[current] += line
    return {k: base64.b64decode(v).decode('utf-8') if v else '' for k, v in contents.items()}


def check(cfg):
    remote = remote_contents(cfg)
    changed = False
    for local, target in FILES.items():
        new = (ROOT / local).read_text(encoding='utf-8')
        old = remote.get(target, '')
        if new == old:
            print(f'gelijk     {target}')
            continue
        changed = True
        print(f'{"nieuw" if not old else "anders":10s} {target}')
        diff = difflib.unified_diff(old.splitlines(), new.splitlines(), 'HA', 'repo', lineterm='', n=1)
        for line in list(diff)[:40]:
            print('    ' + line)
    return changed


def deploy(cfg, restart):
    lines = ['set -eu',
             'backup=/config/backups/ha-peblar-dashboard-$(date +%Y%m%d-%H%M%S)',
             'mkdir -p "$backup" /config/packages /config/dashboards']
    for i, (local, target) in enumerate(FILES.items()):
        data = base64.b64encode((ROOT / local).read_bytes()).decode('ascii')
        lines += [f'if [ -f "{target}" ]; then cp "{target}" "$backup/{i}"; else touch "$backup/{i}.absent"; fi',
                  f'mkdir -p "$(dirname "{target}")"',
                  f'printf %s {data} | base64 -d > "{target}"']
    restore = []
    for i, target in enumerate(FILES.values()):
        restore.append(f'if [ -f "$backup/{i}.absent" ]; then rm -f "{target}"; else cp "$backup/{i}" "{target}"; fi')
    lines += ['echo "Backup: $backup"',
              'if ! ha core check; then',
              *['  ' + r for r in restore],
              '  echo "Configuratiecontrole mislukt; vorige bestanden teruggezet."',
              '  exit 1',
              'fi',
              'echo "Configuratiecontrole geslaagd."']
    if restart:
        lines.append('ha core restart')
    result = run_remote(cfg, '\n'.join(lines) + '\n')
    if result.returncode == 0 and not restart:
        print('Herlaad de YAML (Ontwikkelaarshulpmiddelen > YAML > Alle YAML-configuratie) '
              'of herstart Home Assistant om de wijzigingen te activeren.')
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--check', action='store_true', help='alleen verschillen tonen, niets wijzigen')
    parser.add_argument('--restart', action='store_true', help='Home Assistant herstarten na een geslaagde controle')
    parser.add_argument('--config', default=str(ROOT / 'deploy.local.json'), help='pad naar de verbindingsgegevens')
    args = parser.parse_args()
    cfg_path = pathlib.Path(args.config)
    if not cfg_path.exists():
        sys.exit(f'{cfg_path.name} ontbreekt. Kopieer deploy.local.example.json naar deploy.local.json en vul hem in.')
    cfg = json.loads(cfg_path.read_text(encoding='utf-8'))
    if args.check:
        check(cfg)
        return 0
    return deploy(cfg, args.restart)


if __name__ == '__main__':
    sys.exit(main())
