"""wizard-os#2017: every item an agent tool returns carries a link that opens exactly that item in the app.
python3 -m unittest discover -s tests"""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock
from urllib.parse import parse_qs, urlsplit

os.environ.setdefault('DATA_DIR', tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))
import server  # noqa: E402


def place(link, app):
    """The place in the app a link names, as the shell hands it to the page."""
    u = urlsplit(link)
    q = parse_qs(u.query)
    assert u.path == '/wizard-os-home/' and q['open'] == [app], link
    assert not set(q['page'][0]) & set(' \\'), 'the shell refuses a place with a space: ' + link
    return q['page'][0]


def tool(name, **args):
    r = server.rpc({'id': 1, 'method': 'tools/call', 'params': {'name': name, 'arguments': args}})['result']
    assert json.loads(r['content'][0]['text']) == r['structuredContent']
    return r['structuredContent']


class ItemLinks(unittest.TestCase):
    def test_two_sent_reports_each_get_their_own_link(self):
        answers = [{'receipt': 'rcpt-aaa111', 'status_key': 'received'}, {'receipt': 'rcpt-bbb222', 'status_key': 'received'}]
        with mock.patch.object(server, '_relay_call', side_effect=answers):
            sent = [tool('feedback_send', kind='bug', text=f'The list jumps, report {n}') for n in (1, 2)]
        self.assertEqual([place(s['item']['link'], 'feedback') for s in sent], ['#item=local-rcpt-aaa111', '#item=local-rcpt-bbb222'])
        with mock.patch.object(server, 'refresh_local', side_effect=lambda rows: rows):
            listed = {i['id']: i['link'] for i in tool('feedback_list')['items']}
        for s in sent:
            self.assertEqual(listed[s['item']['id']], s['item']['link'])
        self.assertEqual(tool('feedback_get', id='local-rcpt-aaa111')['link'], sent[0]['item']['link'])

    def test_a_github_item_is_linked_without_changing_what_the_screen_gets(self):
        item = {'id': 'I_kwDOabc=', 'title': 'x'}
        self.assertEqual(place(server.with_link(item)['link'], 'feedback'), '#item=I_kwDOabc%3D')
        self.assertNotIn('link', item)


if __name__ == '__main__':
    unittest.main()
