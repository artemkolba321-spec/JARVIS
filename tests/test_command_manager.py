import tempfile
import unittest
from pathlib import Path

from command_manager import CommandManager


class ShowCommandTests(unittest.TestCase):
    def test_show_command_dispatches_sequence(self):
        with tempfile.TemporaryDirectory() as directory:
            commands = Path(directory) / "commands"
            commands.mkdir()
            (commands / "morning_show.yaml").write_text(
                "name: morning_show\n"
                "type: show\n"
                "triggers:\n  - включи утреннее шоу\n"
                "steps:\n  - weather\n  - news\n  - closing\n"
                "closing: Приятного дня!\n",
                encoding="utf-8",
            )
            manager = CommandManager(Path(directory))
            result = manager.dispatch("Джарвис, включи утреннее шоу")
            self.assertIsNotNone(result)
            self.assertEqual(result["show"]["steps"], ["weather", "news", "closing"])
            self.assertEqual(result["show"]["closing"], "Приятного дня!")
            self.assertFalse(result["shutdown"])


if __name__ == "__main__":
    unittest.main()
