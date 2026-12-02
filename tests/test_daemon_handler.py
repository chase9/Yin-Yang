import subprocess
import unittest
from datetime import time
from unittest.mock import patch

from yin_yang import daemon_handler
from yin_yang.config import config
from yin_yang.meta import Modes, ConfigEvent


class FakeSystemctl:
    """Stands in for helpers.run, so tests never start or stop the real user timer"""

    def __init__(self):
        self.commands: list[list[str]] = []
        self.active = False

    def __call__(self, command: list[str], kwargs=[], stdout=None):
        assert command[:2] == ['systemctl', '--user'], f'Unexpected command {command}'
        self.commands.append(command[2:])
        match command[2]:
            case 'start':
                self.active = True
            case 'stop':
                self.active = False
        return subprocess.CompletedProcess(command, 0)


class DaemonTest(unittest.TestCase):
    def setUp(self) -> None:
        super().setUp()
        self.systemctl = FakeSystemctl()
        patcher = patch.object(daemon_handler.helpers, 'run', self.systemctl)
        patcher.start()
        self.addCleanup(patcher.stop)

        config.reset()
        config.add_event_listener(ConfigEvent.CHANGE, daemon_handler.watcher)
        config.add_event_listener(ConfigEvent.SAVE, daemon_handler.watcher)

    def tearDown(self) -> None:
        super().tearDown()
        config.remove_event_listener(ConfigEvent.CHANGE, daemon_handler.watcher)
        config.remove_event_listener(ConfigEvent.SAVE, daemon_handler.watcher)

    def test_starts_stops(self):
        config.mode = Modes.SCHEDULED
        config.save()
        self.assertTrue(self.systemctl.active)

        config.mode = Modes.MANUAL
        config.save()
        self.assertFalse(self.systemctl.active)

        config.mode = Modes.FOLLOW_SUN
        config.save()
        self.assertTrue(self.systemctl.active)

    def test_updates_times(self):
        config.mode = Modes.SCHEDULED
        time_light = time(6, 0)
        time_dark = time(18, 0)
        config.times = time_light, time_dark
        config.save()

        light, dark = self.read_times()
        self.assertEqual(f'OnCalendar={time_light.isoformat()}\n', light)
        self.assertEqual(f'OnCalendar={time_dark.isoformat()}\n', dark)

        config.mode = Modes.FOLLOW_SUN
        time_light, time_dark = config.times
        config.save()

        light, dark = self.read_times()
        self.assertEqual(f'OnCalendar={time_light.isoformat()}\n', light)
        self.assertEqual(f'OnCalendar={time_dark.isoformat()}\n', dark)

    @staticmethod
    def read_times():
        with open(daemon_handler.TIMER_PATH, 'r') as file:
            lines = file.readlines()
            light, dark = lines[4:6]
        return light, dark

    def test_updates_timer(self):
        config.mode = Modes.SCHEDULED
        config.save()

        self.assertTrue(self.systemctl.active)

        config.mode = Modes.MANUAL
        config.save()

        self.assertFalse(self.systemctl.active)

        config.mode = Modes.FOLLOW_SUN
        config.save()

        self.assertTrue(self.systemctl.active)


if __name__ == '__main__':
    unittest.main()
