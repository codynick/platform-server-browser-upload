#!/usr/bin/env python3
"""Server-console bootstrap/recovery. Passwords are prompted, never arguments."""
import argparse
import getpass
import json
import os
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', default='/etc/codynick-cas/config.json')
    parser.add_argument('--database')
    parser.add_argument('--bootstrap', action='store_true', help='Do nothing if superadmin is already provisioned')
    args = parser.parse_args()
    path = Path(args.config)
    if path.exists():
        for key, value in json.loads(path.read_text()).items(): os.environ[key] = str(value)
    if args.database: os.environ['DATABASE'] = args.database
    # Works both from source and the installed backend directory.
    backend = Path(__file__).resolve().parent / 'backend'
    if backend.is_dir(): sys.path.insert(0, str(backend))
    import app
    from local_auth import provision_superadmin
    with app.database() as db:
        exists = db.execute("SELECT 1 FROM auth_meta WHERE key='superadmin'").fetchone()
    if exists and args.bootstrap:
        print('Superadmin already configured; existing password and accounts retained.')
        return
    print('Configure local superadmin: ID 1 / admin / info@codynick.com.')
    print('Existing matching email account and its projects will be retained.')
    first = getpass.getpass('New superadmin password (at least 12 characters): ')
    second = getpass.getpass('Confirm superadmin password: ')
    if first != second: raise ValueError('Passwords do not match. No password was changed.')
    with app.database() as db: provision_superadmin(db, first)
    print('Superadmin configured. Recovery login: /superadmin/sign-in')


if __name__ == '__main__':
    try: main()
    except (ValueError, OSError) as exc:
        print('ERROR: ' + str(exc), file=sys.stderr)
        raise SystemExit(1)
