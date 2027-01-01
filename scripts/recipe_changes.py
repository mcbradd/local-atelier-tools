"""Report changed fields without echoing input values or running graphs."""
import argparse
import json
from pathlib import Path


def fields(path):
    graph = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(graph, dict) or not graph:
        raise ValueError('Expected an API graph')
    result = {}
    for key, node in graph.items():
        if not isinstance(node, dict) or not isinstance(node.get('inputs'), dict) or not node.get('class_type'):
            raise ValueError('Expected API node IDs, class_type and inputs')
        result[key, 'class_type'] = node['class_type']
        for name, value in node['inputs'].items():
            result[key, 'inputs.' + name] = value
    return result


def changes(before, after):
    a, b = fields(before), fields(after)
    return [dict(node=key, field=name, change='added' if (key,name) not in a else
                 'removed' if (key,name) not in b else 'modified')
            for key, name in sorted(a.keys() | b.keys())
            if (key,name) not in a or (key,name) not in b or
            json.dumps(a[key,name], sort_keys=True) != json.dumps(b[key,name], sort_keys=True)]


def main():
    p = argparse.ArgumentParser(prog='atelier changes', description=__doc__)
    p.add_argument('--baseline', type=Path, required=True)
    p.add_argument('--input', type=Path, required=True)
    p.add_argument('--only', nargs='+', help='Allowed input field names, e.g. seed filename_prefix')
    args = p.parse_args()
    rows = changes(args.baseline, args.input)
    print(json.dumps(rows, indent=2))
    if args.only and any(r['field'] not in {'inputs.' + k for k in args.only} for r in rows):
        raise SystemExit('Unexpected recipe changes')
