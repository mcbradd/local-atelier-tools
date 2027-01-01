"""Apply trusted issue commands with a fresh read under the per-issue Actions lock."""
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

STATES = {'ready', 'active', 'review', 'blocked'}
COMMANDS = {'/claim':'active', '/review':'review', '/block':'blocked', '/resume':'active', '/release':'ready'}


def transition(issue, actor, command):
    labels = {item['name'] for item in issue['labels']}
    owners = [user['login'] for user in issue['assignees']]
    if issue['state'] != 'open' or 'pull_request' in issue or command not in COMMANDS:
        return
    if command == '/claim':
        if owners or labels & STATES != {'ready'}:
            return
    elif owners != [actor] or not labels.intersection({'active','review','blocked'}):
        return
    return {'assignees': [] if command == '/release' else [actor],
            'labels': sorted((labels - STATES) | {COMMANDS[command]})}


def api(path, payload=None):
    url = 'https://api.github.com/repos/' + os.environ['GITHUB_REPOSITORY'] + path
    headers = {'Authorization': 'Bearer ' + os.environ['GH_TOKEN'], 'Content-Type':'application/json'}
    req = Request(url, headers=headers, method='PATCH' if payload else 'GET',
                  data=json.dumps(payload).encode() if payload else None)
    with urlopen(req,timeout=20) as response:
        return json.load(response)


def main():
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    comment = event['comment']
    actor = comment['user']['login']
    command = comment['body'].strip().splitlines()[0].strip()
    if command not in COMMANDS:
        return
    permission = api(f'/collaborators/{actor}/permission')['permission']
    if permission not in {'admin','write','maintain'}:
        return
    path = '/issues/' + str(int(event['issue']['number']))
    patch = transition(api(path), actor, command)
    if patch:
        updated = api(path, patch)
        assert [user['login'] for user in updated['assignees']] == patch['assignees']
        assert sorted(label['name'] for label in updated['labels']) == patch['labels']
        print('Updated',path,command)
    else:
        print('No change. Check issue state and ownership.')


if __name__ == '__main__':
    main()
