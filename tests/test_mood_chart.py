import importlib.util
import json
import string
import sys
import tempfile
import types
import unittest
import zlib
from pathlib import Path
from unittest import mock


def load_mood_bot_module():
    discord = types.ModuleType("discord")
    discord.Intents = types.SimpleNamespace(default=lambda: object())
    discord.ButtonStyle = types.SimpleNamespace(danger=1, primary=2, success=3)
    discord.File = lambda *args, **kwargs: None
    discord.User = type("User", (), {})
    discord.Member = type("Member", (), {})
    discord.Interaction = type("Interaction", (), {})

    ui = types.ModuleType("discord.ui")

    class View:
        def __init__(self, *args, **kwargs):
            pass

        def add_item(self, item):
            pass

    class Button:
        def __init__(self, *args, **kwargs):
            pass

    ui.View = View
    ui.Button = Button
    discord.ui = ui

    ext = types.ModuleType("discord.ext")
    commands = types.ModuleType("discord.ext.commands")

    class Bot:
        def __init__(self, *args, **kwargs):
            pass

        def add_view(self, view):
            pass

    commands.Bot = Bot
    tasks = types.ModuleType("discord.ext.tasks")

    def loop(*args, **kwargs):
        def decorator(fn):
            fn.start = lambda: None
            fn.before_loop = lambda before: before
            return fn

        return decorator

    tasks.loop = loop
    ext.commands = commands
    ext.tasks = tasks

    sys.modules.update(
        {
            "discord": discord,
            "discord.ui": ui,
            "discord.ext": ext,
            "discord.ext.commands": commands,
            "discord.ext.tasks": tasks,
        }
    )

    spec = importlib.util.spec_from_file_location(
        "mood_bot_under_test",
        Path(__file__).resolve().parents[1] / "mood_bot.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class MoodChartTest(unittest.TestCase):
    def read_png_rows(self, path: Path, width: int, height: int):
        png = path.read_bytes()
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        offset = 8
        compressed = bytearray()
        while offset < len(png):
            size = int.from_bytes(png[offset : offset + 4], "big")
            kind = png[offset + 4 : offset + 8]
            data = png[offset + 8 : offset + 8 + size]
            offset += 12 + size
            if kind == b"IDAT":
                compressed.extend(data)
            elif kind == b"IEND":
                break

        raw = zlib.decompress(bytes(compressed))
        rows = []
        offset = 0
        for _ in range(height):
            self.assertEqual(raw[offset], 0)
            offset += 1
            rows.append(raw[offset : offset + width * 3])
            offset += width * 3
        return rows

    def pixel_at(self, rows, x: int, y: int):
        offset = x * 3
        return tuple(rows[y][offset : offset + 3])

    def test_weekday_colors_keep_labels_dark_and_bars_pastel(self):
        module = load_mood_bot_module()

        expected = {
            "2026-06-12": ((71, 85, 105), (220, 225, 230)),
            "2026-06-13": ((56, 189, 248), (186, 230, 253)),
            "2026-06-14": ((244, 114, 182), (251, 183, 212)),
        }

        for raw_date, (label_color, bar_color) in expected.items():
            with self.subTest(raw_date=raw_date):
                self.assertEqual(module.mood_label_color(raw_date), label_color)
                self.assertEqual(module.mood_bar_color(raw_date), bar_color)

    def test_invalid_date_falls_back_to_weekday_colors(self):
        module = load_mood_bot_module()

        self.assertEqual(module.mood_label_color("not-a-date"), (71, 85, 105))
        self.assertEqual(module.mood_bar_color("not-a-date"), (220, 225, 230))

    def test_generate_chart_colors_each_bar_by_weekday(self):
        module = load_mood_bot_module()
        chart_path = Path(__file__).with_name("mood_chart_weekday_colors_test.png")
        self.addCleanup(lambda: chart_path.exists() and chart_path.unlink())

        module.generate_chart(
            [
                ("2026-06-12", 5),
                ("2026-06-13", 5),
                ("2026-06-14", 5),
            ],
            chart_path,
        )

        rows = self.read_png_rows(chart_path, 900, 420)
        self.assertEqual(self.pixel_at(rows, 60, 350), (220, 225, 230))
        self.assertEqual(self.pixel_at(rows, 462, 350), (186, 230, 253))
        self.assertEqual(self.pixel_at(rows, 865, 350), (251, 183, 212))

    def test_generate_chart_draws_date_labels_under_x_axis(self):
        module = load_mood_bot_module()
        chart_path = Path(__file__).with_name("mood_chart_test.png")
        self.addCleanup(lambda: chart_path.exists() and chart_path.unlink())

        module.generate_chart(
            [("2026-06-01", 3), ("2026-06-02", 6), ("2026-06-03", 8)],
            chart_path,
        )

        width, height = 900, 420
        rows = self.read_png_rows(chart_path, width, height)

        label_rows = rows[370:410]
        self.assertTrue(
            any(
                row[index : index + 3] != bytes((248, 250, 252))
                for row in label_rows
                for index in range(0, len(row), 3)
            )
        )

    def test_default_messages_are_flat_english(self):
        module = load_mood_bot_module()

        self.assertEqual(module.MESSAGES['recorded'], 'Recorded.')
        self.assertNotIn('!', module.MESSAGES['prompt'])
        self.assertEqual(module.stats_text([]), 'No records yet.')

    def test_bundled_japanese_messages(self):
        module = load_mood_bot_module()
        messages = module.load_messages('ja')

        self.assertEqual(messages['recorded'], '記録しました。')
        self.assertIn('今日の気分', messages['prompt'])

    def test_all_bundled_locales_have_complete_templates(self):
        module = load_mood_bot_module()
        expected_locales = {
            'de', 'en', 'es', 'fr', 'hi', 'id', 'it', 'ja', 'ko',
            'pt-BR', 'ru', 'zh-CN', 'zh-TW',
        }
        expected_keys = set(module.DEFAULT_MESSAGES['en'])
        expected_fields = {
            'today_mood': {'score'},
            'stats': {'count', 'latest', 'latest_date', 'average_7', 'average', 'low', 'high'},
        }

        self.assertEqual(set(module.DEFAULT_MESSAGES), expected_locales)
        for locale, messages in module.DEFAULT_MESSAGES.items():
            with self.subTest(locale=locale):
                self.assertEqual(set(messages), expected_keys)
                for key, fields in expected_fields.items():
                    actual = {
                        field_name
                        for _, field_name, _, _ in string.Formatter().parse(messages[key])
                        if field_name
                    }
                    self.assertEqual(actual, fields)

    def test_custom_message_file_overrides_selected_keys(self):
        module = load_mood_bot_module()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'messages.json'
            path.write_text(json.dumps({'recorded': 'Saved.'}), encoding='utf-8')

            messages = module.load_messages('en', str(path))

        self.assertEqual(messages['recorded'], 'Saved.')
        self.assertEqual(messages['updated'], 'Updated.')

    def test_unknown_custom_message_key_is_rejected(self):
        module = load_mood_bot_module()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'messages.json'
            path.write_text(json.dumps({'unknown': 'value'}), encoding='utf-8')

            with self.assertRaisesRegex(ValueError, 'Unknown message keys'):
                module.load_messages('en', str(path))

    def test_console_text_handles_unsupported_characters(self):
        module = load_mood_bot_module()
        with mock.patch.object(module.sys, 'stdout', types.SimpleNamespace(encoding='cp932')):
            self.assertIn('\\u', module.console_text('記錄'))

    def test_sample_log_contains_30_valid_chronological_entries(self):
        module = load_mood_bot_module()
        path = Path(__file__).resolve().parents[1] / 'examples' / 'sample_mood_log.json'
        entries = json.loads(path.read_text(encoding='utf-8'))
        dates = [module.parse_entry_date(entry) for entry in entries]

        self.assertEqual(len(entries), 30)
        self.assertTrue(all(date is not None for date in dates))
        self.assertEqual(dates, sorted(dates))
        self.assertTrue(all(0 <= int(entry['mood_score']) <= 10 for entry in entries))


if __name__ == "__main__":
    unittest.main()
