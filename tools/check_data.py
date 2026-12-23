#!/usr/bin/env python3
"""Check all text data against the JSON schemas.

  pip install jsonschema
  python3 tools/check_data.py
"""
import glob, json, os, sys
import jsonschema, jsonschema.validators

TOP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
load = lambda p: json.load(open(os.path.join(TOP, p), encoding='utf-8'))
JOBS = [('schema/verse.schema.json', sorted(glob.glob(os.path.join(TOP, 'dhammapada/data/chapters/*.json')))),
        ('schema/sutta.schema.json', [os.path.join(TOP, 'dhammacakka/data/dhammacakka.json')])]
errors = files = 0
for schema, paths in JOBS:
    s = load(schema)
    check = jsonschema.validators.validator_for(s)(s)
    for p in paths:
        files += 1
        for err in check.iter_errors(json.load(open(p, encoding='utf-8'))):
            errors += 1
            print(f'{os.path.relpath(p, TOP)}: {"/".join(map(str, err.path))}: {err.message[:200]}')
print(f'{files} files checked, {errors} errors')
sys.exit(1 if errors else 0)
