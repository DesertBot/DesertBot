import unittest
from types import SimpleNamespace
from unittest.mock import patch

from desertbot.message import IRCMessage
from desertbot.modules.commands.Roll import Roll
from desertbot.user import IRCUser


class RollTest(unittest.TestCase):
    def setUp(self):
        self.bot = SimpleNamespace(commandChar='!', nick='DesertBot')
        self.command = Roll()
        self.command.bot = self.bot
        self.command.onLoad()

    def roll(self, text):
        message = IRCMessage('PRIVMSG', IRCUser('Pat'), None, text, self.bot)
        return self.command.handleCommand(message)

    def testIndependentRolls(self):
        with patch('random.randint', side_effect=[1, 2, 3, 4, 5, 6]):
            response = self.roll('!roll 3x2d6 + 1 #attack')
        self.assertEqual(response.response, 'Pat rolled: 4, 8, 12 attack')
        self.assertEqual(response.Metadata['var']['rollTotal'], 24)
        self.assertEqual(response.target, 'Pat')

    def testRepeatSuffix(self):
        response = self.roll('!roll (4d1dl + 1) x 3 #stats')
        self.assertEqual(response.response, 'Pat rolled: 4, 4, 4 stats')

    def testVerbose(self):
        response = self.roll('!rollv 2x1d1')
        self.assertEqual(response.response, 'Pat rolled: [1d1: 1 (1); 1d1: 1 (1)] 1, 1')
        self.assertIn("LOTS O' DICE", self.roll('!rollv 10x20d1').response)

    def testOrdinaryRoll(self):
        response = self.roll('!rollv 2d1 + 3 #attack x3')
        self.assertEqual(response.response, 'Pat rolled: [2d1: 1,1 (2)] 5 attack x3')
        self.assertEqual(response.Metadata['var']['rollTotal'], 5)

    def testLimits(self):
        response = self.roll('!roll 20x1d1')
        self.assertEqual(response.Metadata['var']['rollTotal'], 20)
        for count in ('0', '21', '9' * 5000):
            with self.subTest(count=count[:10]):
                response = self.roll('!roll ' + count + 'x1d1')
                self.assertIn('between 1 and 20', response.response)
        self.assertTrue(self.roll('!roll 20x501d1').response.startswith('Error:'))
        self.assertTrue(self.roll('!roll 20x10^50').response.startswith('Error:'))

    def testError(self):
        self.assertEqual(self.roll('!roll 2x1d0').response, self.roll('!roll 1d0').response)
