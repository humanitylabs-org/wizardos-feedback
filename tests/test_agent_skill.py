"""The agent files feedback for the owner (WizardOS, 16 Dec 2026: the onboarding has no Feedback step; the owner tells
the agent, and Feedback is where he checks the status)."""
import importlib.util
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = (ROOT / 'skill/SKILL.md').read_text()


def server():
    spec = importlib.util.spec_from_file_location('fb_server_skill', ROOT / 'app/server.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class AgentSkill(unittest.TestCase):
    def test_description_loads_on_bug_and_feature_words(self):
        desc = re.search(r'^description: (.+)$', SKILL, re.M).group(1)
        for word in ('bug', 'broken', 'feature', 'feedback'):
            self.assertIn(word, desc)
        self.assertNotIn(': ', desc, 'a ": " in the plain YAML scalar makes Hermes skip the skill')

    def test_skill_files_it_with_context_and_points_at_status(self):
        for required in ('File it with `feedback_send` in the same turn', 'useful context', 'WizardOS version',
                         'Never include private content', 'check its status in **Feedback**',
                         'Claim it was\n   sent only when `feedback_send` returned without an error'):
            self.assertIn(required, SKILL)
        self.assertNotIn('open Feedback and write', SKILL)

    def test_tool_and_server_instructions_say_the_same(self):
        s = server()
        send = next(t for t in s.TOOLS if t['name'] == 'feedback_send')['description']
        for required in ('useful context', 'check its status in Feedback', 'never ask for a token'):
            self.assertIn(required, send)
        self.assertIn('file it with feedback_send', s.INSTRUCTIONS)
        self.assertIn(f'version: {s.VERSION}', SKILL)


if __name__ == '__main__':
    unittest.main()
