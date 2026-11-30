"""Inspect every saved image layer independently (educational dummy only)."""
import argparse
import io
import json
import tarfile
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('archive')
p.add_argument('--expect', choices=['leaky', 'safe'], required=True)
a = p.parse_args()
needle = Path(__file__).with_name('secret.txt').read_bytes().strip()
found = False
with tarfile.open(a.archive, 'r:*') as archive:
    manifest = json.load(archive.extractfile('manifest.json'))
    for image in manifest:
        config = archive.extractfile(image['Config']).read()
        print('config contains dummy:', needle in config)
        found |= needle in config
        for i, path in enumerate(image['Layers'], 1):
            raw = archive.extractfile(path).read()
            with tarfile.open(fileobj=io.BytesIO(raw), mode='r:*') as layer:
                for member in layer:
                    if '.wh.secret.txt' in member.name:
                        print(f'layer {i}: whiteout {member.name}')
                    if member.isfile():
                        payload = layer.extractfile(member).read()
                        if needle in payload:
                            found = True
                            print(f'layer {i}: {member.name}: {needle.decode()}')
print('Dummy found:', found)
assert found == (a.expect == 'leaky')
