"""The install recipe runs the code inlined in runtipi/docker-compose.yml, not the files in this repo.

0.3.3 changed app/server.py but shipped 0.3.2's inlined copy, so every box that installed "0.3.3" still asked a new
owner to sign in with GitHub. Every file the recipe carries must equal its source (run `wam package-inline .`)."""
import base64
import json
import re
import unittest
import zlib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def inlined():
    compose = yaml.safe_load((ROOT / 'runtipi/docker-compose.yml').read_text())
    cmd = '\n'.join(compose['services']['feedback']['command'])
    blob = re.search(r"b64decode\('([^']+)'\)", cmd).group(1)
    return json.loads(zlib.decompress(base64.b64decode(blob)))


class InlineRecipe(unittest.TestCase):
    def test_every_inlined_file_matches_its_source(self):
        files = inlined()
        self.assertIn('app/server.py', files)
        stale = [name for name, text in files.items() if (ROOT / name).read_text() != text]
        self.assertEqual(stale, [], 'run `wam package-inline .`: the recipe carries old copies')

    def test_recipe_server_sends_signed_out(self):
        self.assertNotIn("anonymous'", inlined()['app/server.py'].split('def route(')[1].split('def send_path')[0])


if __name__ == '__main__':
    unittest.main()
