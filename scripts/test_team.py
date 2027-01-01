import unittest
from scripts.team import transition


class Team(unittest.TestCase):
    def test_lifecycle(self):
        issue = dict(state='open',labels=[dict(name='ready'),dict(name='cli')],assignees=[])
        for command, status in [('/claim','active'),('/block','blocked'),('/resume','active'),
                                ('/review','review'),('/release','ready')]:
            result = transition(issue,'owner',command)
            self.assertEqual(set(result['labels']), {status,'cli'})
            issue.update(labels=[dict(name=k) for k in result['labels']],
                         assignees=[dict(login=k) for k in result['assignees']])
            if status != 'ready':
                self.assertIsNone(transition(issue,'other','/claim'))
                self.assertIsNone(transition(issue,'other','/release'))
        self.assertEqual(issue['assignees'],[])

    def test_ignore(self):
        issue = dict(state='open',labels=[],assignees=[])
        self.assertIsNone(transition(issue,'owner','/claim'))
        issue['labels']=[dict(name='ready')]
        for extra in [{'state':'closed'},{'pull_request':{}}]:
            self.assertIsNone(transition(issue | extra,'owner','/claim'))
        self.assertIsNone(transition(issue,'owner','/claim && anything'))
