"""
Created on May 10, 2014

@author: StarlitGhost
"""
import re

import pyhedrals as dice
from twisted.plugin import IPlugin
from zope.interface import implementer

from desertbot.message import IRCMessage
from desertbot.moduleinterface import IModule
from desertbot.modules.commandinterface import BotCommand
from desertbot.response import IRCResponse


MAX_REPEATS = 20


@implementer(IPlugin, IModule)
class Roll(BotCommand):
    def triggers(self):
        return ['roll', 'rollv']

    def help(self, query):
        return ('roll(v) - dice roller, \'rollv\' outputs every roll.'
                ' supported operators are'
                ' #d#(kh#/kl#/dh#/dl#/!/r/ro/c/s/sa/sd), + - * / % ^ ( ) #comments'
                f' | repeat up to {MAX_REPEATS} times, e.g. 10x2d20 or 2d20x10'
                ' | see https://git.io/pyhedrals-help for example usage'
                ' and a detailed explanation of the dice modifiers')

    def onLoad(self):
        self.roller = dice.DiceRoller()

    def _roll(self, parameters):
        expression, marker, comment = parameters.partition('#')
        parts = re.split('[xX]', expression, maxsplit=1)
        if len(parts) == 1:
            return [self.roller.parse(parameters)]

        count, expression = (part.strip() for part in parts)
        if not count.isdecimal():
            count, expression = expression, count
        if not count.isdecimal() or len(count) > len(str(MAX_REPEATS)) or not 1 <= int(count) <= MAX_REPEATS:
            raise dice.InvalidOperandsException(f'repeat count must be between 1 and {MAX_REPEATS}')

        # Share the parser's per-dice-expression limit across all repetitions.
        count = int(count)
        roller = dice.DiceRoller(maxDice=self.roller.parser.MAX_DICE // count)
        expression += marker + comment
        return [roller.parse(expression) for _ in range(count)]

    def execute(self, message: IRCMessage):
        verbose = False
        if message.command.lower().endswith('v'):
            verbose = True
            
        if not message.parameters.strip():
            return IRCResponse(('Error: roll what? (roll expects #d# dice expressions, '
                                f'see {self.bot.commandChar}help roll for details)'), message.replyTo)

        try:
            results = self._roll(message.parameters)
            totals = ', '.join(str(result.result) for result in results)
        except (OverflowError, ValueError):
            return IRCResponse('Error: result too large to calculate', message.replyTo)
        except (ZeroDivisionError,
                dice.UnknownCharacterException,
                dice.SyntaxErrorException,
                dice.InvalidOperandsException,
                RecursionError,
                NotImplementedError) as e:
            return IRCResponse('Error: {}'.format(e), message.replyTo)

        if verbose:
            rollString = '; '.join(' | '.join(result.strings()) for result in results)

            if len(rollString) > 200:
                rollString = "LOTS O' DICE"

            response = '{} rolled: [{}] {}'.format(message.user.nick, rollString, totals)

        else:
            response = '{} rolled: {}'.format(message.user.nick, totals)

        if results[0].description:
            response += ' {}'.format(results[0].description)

        if len(results) > 1 and len(response) > 700:
            return IRCResponse('Error: results too long, try fewer rolls', message.replyTo)

        total = sum(result.result for result in results)
        return IRCResponse(response, message.replyTo, metadata={'var': {'rollTotal': total}})


roll = Roll()
