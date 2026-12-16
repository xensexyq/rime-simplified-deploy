"""Seed an absent Rime Ice tree and validate the compiled dictionaries."""
import argparse
import json
import os
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile


def seed(source, target):
    schema = 'rime_ice.schema.yaml'
    if (target / schema).is_file():
        return
    if not (source / schema).is_file() or (source / schema).is_symlink():
        raise ValueError('Missing Rime Ice schema in seed directory')
    directories = {'cn_dicts', 'en_dicts', 'lua', 'opencc'}
    # Copy the schema last so a failed seed can be resumed.
    for item in sorted(source.iterdir(), key=lambda p: (p.name == schema, p.name)):
        if item.is_symlink() or (item.name not in directories | {'custom_phrase.txt'}
                                 and item.suffix not in {'.yaml', '.lua'}):
            continue
        for path in item.rglob('*') if item.is_dir() else [item]:
            if not path.is_file() or path.is_symlink():
                continue
            out = target / path.relative_to(source)
            if out.is_symlink() or out.exists():
                continue
            if not out.resolve().is_relative_to(target.resolve()):
                raise ValueError('Refusing to seed outside Rime user directory')
            out.parent.mkdir(parents=True, exist_ok=True)
            with path.open('rb') as reader, NamedTemporaryFile(dir=out.parent) as tmp:
                shutil.copyfileobj(reader, tmp)
                tmp.flush()
                os.link(tmp.name, out)


def check(root, english):
    import yaml
    build = root / 'build'
    try:
        schema = yaml.safe_load((build / 'rime_ice.schema.yaml').read_text())
        translators = schema['engine']['translators']
        dependencies = schema['schema'].get('dependencies', [])
        for name, enabled in [('xense_common_phrases', True), ('xense_english_words', english)]:
            active = 'table_translator@' + name in translators
            if active != (name in dependencies) or (enabled is not None and enabled != active):
                return 'Translator or dependency mismatch for ' + name
            if active and not (build / (name + '.table.bin')).is_file():
                return 'Missing compiled dictionary ' + name
        filters = schema['engine'].get('filters', [])
        if (schema.get('xense_common_phrases', {}).get('shortcut_version') != 2
                or not (root / 'xense_local').is_dir()
                or 'lua_filter@*xense_shortcuts' not in filters
                or 'uniquifier@xense_shortcuts' not in filters
                or not (build / 'xense_common_phrases.schema.yaml').is_file()
                or not (root / 'lua/xense_shortcuts.lua').is_file()):
            return 'Deploy updated Rime shortcuts'
    except (KeyError, TypeError, OSError, yaml.YAMLError, AttributeError):
        return 'Deploy Rime Ice terminology'
    return ''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('--seed', type=Path)
    parser.add_argument('--english', choices=['0', '1'])
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.seed:
        seed(args.seed, args.root)
        return 0
    need_seed = not (args.root / 'rime_ice.schema.yaml').is_file()
    try:
        error = 'Missing Rime Ice schema' if need_seed else check(
            args.root, None if args.english is None else args.english == '1')
    except ImportError:
        error = 'Install python3-yaml'
    detail = error or 'Compiled Rime Ice configuration verified.'
    result = dict(component='rime-simplified-deploy', status='missing' if error else 'ready',
                  detail=detail, needs=['rime-ice'] if need_seed else [])
    print(json.dumps(result) if args.json else detail)
    return int(bool(error) and not args.dry_run)


if __name__ == '__main__':
    raise SystemExit(main())
