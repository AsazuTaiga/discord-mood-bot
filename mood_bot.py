#!/usr/bin/env python3
import asyncio
import json
import math
import os
import struct
import sys
import tempfile
import zlib
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

import discord
from discord.ext import commands, tasks

DEFAULT_MESSAGES = {
    'en': {
        'prompt': 'How was your day? Select a score from 0 (very difficult) to 10 (excellent).',
        'unauthorized': 'Only approved users can record a mood.',
        'recorded': 'Recorded.',
        'updated': 'Updated.',
        'today_mood': "Today's mood: {score}",
        'no_records': 'No records yet.',
        'stats': 'Records: {count} / Latest: {latest} ({latest_date}) / Last 7 average: {average_7:.1f} / Overall average: {average:.1f} / Range: {low}-{high}',
    },
    'ja': {
        'prompt': '今日の気分を0（とてもつらい）から10（とても良い）で選んでください。',
        'unauthorized': '許可されたユーザーだけが気分を記録できます。',
        'recorded': '記録しました。',
        'updated': '更新しました。',
        'today_mood': '今日の気分: {score}',
        'no_records': 'まだ記録がありません。',
        'stats': '記録: {count}件 / 最新: {latest} ({latest_date}) / 直近7件平均: {average_7:.1f} / 全体平均: {average:.1f} / 範囲: {low}-{high}',
    },
    'zh-CN': {
        'prompt': '请用0（非常糟糕）到10（非常好）评价今天的心情。',
        'unauthorized': '只有获准的用户可以记录心情。',
        'recorded': '已记录。',
        'updated': '已更新。',
        'today_mood': '今天的心情：{score}',
        'no_records': '暂无记录。',
        'stats': '记录：{count}条 / 最新：{latest}（{latest_date}）/ 最近7条平均：{average_7:.1f} / 总体平均：{average:.1f} / 范围：{low}-{high}',
    },
    'zh-TW': {
        'prompt': '請用0（非常糟糕）到10（非常好）評價今天的心情。',
        'unauthorized': '只有獲准的使用者可以記錄心情。',
        'recorded': '已記錄。',
        'updated': '已更新。',
        'today_mood': '今天的心情：{score}',
        'no_records': '目前沒有記錄。',
        'stats': '記錄：{count}筆 / 最新：{latest}（{latest_date}）/ 最近7筆平均：{average_7:.1f} / 整體平均：{average:.1f} / 範圍：{low}-{high}',
    },
    'ko': {
        'prompt': '오늘의 기분을 0(매우 힘듦)부터 10(매우 좋음)까지 선택해 주세요.',
        'unauthorized': '허용된 사용자만 기분을 기록할 수 있습니다.',
        'recorded': '기록했습니다.',
        'updated': '업데이트했습니다.',
        'today_mood': '오늘의 기분: {score}',
        'no_records': '아직 기록이 없습니다.',
        'stats': '기록: {count}개 / 최신: {latest} ({latest_date}) / 최근 7개 평균: {average_7:.1f} / 전체 평균: {average:.1f} / 범위: {low}-{high}',
    },
    'es': {
        'prompt': 'Evalúa tu estado de ánimo de hoy de 0 (muy difícil) a 10 (excelente).',
        'unauthorized': 'Solo los usuarios autorizados pueden registrar su estado de ánimo.',
        'recorded': 'Registrado.',
        'updated': 'Actualizado.',
        'today_mood': 'Estado de ánimo de hoy: {score}',
        'no_records': 'Aún no hay registros.',
        'stats': 'Registros: {count} / Último: {latest} ({latest_date}) / Promedio de los últimos 7: {average_7:.1f} / Promedio general: {average:.1f} / Rango: {low}-{high}',
    },
    'fr': {
        'prompt': "Évaluez votre humeur du jour de 0 (très difficile) à 10 (excellente).",
        'unauthorized': "Seuls les utilisateurs autorisés peuvent enregistrer leur humeur.",
        'recorded': 'Enregistré.',
        'updated': 'Mis à jour.',
        'today_mood': "Humeur du jour : {score}",
        'no_records': "Aucun enregistrement pour le moment.",
        'stats': 'Enregistrements : {count} / Dernier : {latest} ({latest_date}) / Moyenne des 7 derniers : {average_7:.1f} / Moyenne générale : {average:.1f} / Plage : {low}-{high}',
    },
    'de': {
        'prompt': 'Bewerte deine heutige Stimmung von 0 (sehr schwierig) bis 10 (ausgezeichnet).',
        'unauthorized': 'Nur autorisierte Benutzer können eine Stimmung erfassen.',
        'recorded': 'Gespeichert.',
        'updated': 'Aktualisiert.',
        'today_mood': 'Heutige Stimmung: {score}',
        'no_records': 'Noch keine Einträge vorhanden.',
        'stats': 'Einträge: {count} / Neuester: {latest} ({latest_date}) / Durchschnitt der letzten 7: {average_7:.1f} / Gesamtdurchschnitt: {average:.1f} / Bereich: {low}-{high}',
    },
    'pt-BR': {
        'prompt': 'Avalie seu humor de hoje de 0 (muito difícil) a 10 (excelente).',
        'unauthorized': 'Somente usuários autorizados podem registrar o humor.',
        'recorded': 'Registrado.',
        'updated': 'Atualizado.',
        'today_mood': 'Humor de hoje: {score}',
        'no_records': 'Ainda não há registros.',
        'stats': 'Registros: {count} / Mais recente: {latest} ({latest_date}) / Média dos últimos 7: {average_7:.1f} / Média geral: {average:.1f} / Intervalo: {low}-{high}',
    },
    'it': {
        'prompt': 'Valuta il tuo umore di oggi da 0 (molto difficile) a 10 (eccellente).',
        'unauthorized': "Solo gli utenti autorizzati possono registrare l'umore.",
        'recorded': 'Registrato.',
        'updated': 'Aggiornato.',
        'today_mood': 'Umore di oggi: {score}',
        'no_records': 'Non ci sono ancora registrazioni.',
        'stats': 'Registrazioni: {count} / Più recente: {latest} ({latest_date}) / Media delle ultime 7: {average_7:.1f} / Media generale: {average:.1f} / Intervallo: {low}-{high}',
    },
    'ru': {
        'prompt': 'Оцените своё настроение сегодня от 0 (очень тяжело) до 10 (отлично).',
        'unauthorized': 'Только авторизованные пользователи могут записывать настроение.',
        'recorded': 'Записано.',
        'updated': 'Обновлено.',
        'today_mood': 'Настроение сегодня: {score}',
        'no_records': 'Записей пока нет.',
        'stats': 'Записей: {count} / Последняя: {latest} ({latest_date}) / Среднее за последние 7: {average_7:.1f} / Общее среднее: {average:.1f} / Диапазон: {low}-{high}',
    },
    'hi': {
        'prompt': 'आज के मनोदशा को 0 (बहुत कठिन) से 10 (बहुत अच्छा) तक चुनें।',
        'unauthorized': 'केवल अधिकृत उपयोगकर्ता मनोदशा दर्ज कर सकते हैं।',
        'recorded': 'दर्ज किया गया।',
        'updated': 'अपडेट किया गया।',
        'today_mood': 'आज का मनोदशा स्कोर: {score}',
        'no_records': 'अभी कोई रिकॉर्ड नहीं है।',
        'stats': 'रिकॉर्ड: {count} / नवीनतम: {latest} ({latest_date}) / अंतिम 7 का औसत: {average_7:.1f} / कुल औसत: {average:.1f} / सीमा: {low}-{high}',
    },
    'id': {
        'prompt': 'Nilai suasana hati hari ini dari 0 (sangat sulit) hingga 10 (sangat baik).',
        'unauthorized': 'Hanya pengguna yang diizinkan yang dapat mencatat suasana hati.',
        'recorded': 'Tersimpan.',
        'updated': 'Diperbarui.',
        'today_mood': 'Suasana hati hari ini: {score}',
        'no_records': 'Belum ada catatan.',
        'stats': 'Catatan: {count} / Terbaru: {latest} ({latest_date}) / Rata-rata 7 terakhir: {average_7:.1f} / Rata-rata keseluruhan: {average:.1f} / Rentang: {low}-{high}',
    },
}


def parse_prompt_time(value: str) -> time:
    try:
        hour, minute = (int(part) for part in value.split(':', 1))
        return time(hour, minute)
    except (TypeError, ValueError):
        raise ValueError('MOOD_BOT_PROMPT_TIME must use HH:MM format') from None


def load_messages(locale: str, custom_path: str | None = None) -> dict[str, str]:
    if locale not in DEFAULT_MESSAGES:
        supported = ', '.join(sorted(DEFAULT_MESSAGES))
        raise ValueError(f'Unsupported MOOD_BOT_LOCALE {locale!r}. Supported locales: {supported}')
    messages = dict(DEFAULT_MESSAGES[locale])
    if custom_path:
        custom = json.loads(Path(custom_path).expanduser().read_text(encoding='utf-8'))
        if not isinstance(custom, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in custom.items()):
            raise ValueError('MOOD_BOT_MESSAGES_FILE must contain a JSON object with string values')
        unknown = sorted(set(custom) - set(messages))
        if unknown:
            raise ValueError(f'Unknown message keys: {", ".join(unknown)}')
        messages.update(custom)
    return messages


def configure_from_env() -> None:
    global BASE, ENV_PATH, DATA_PATH, STATE_PATH, CHART_PATH, TZ, PROMPT_TIME, MESSAGES
    BASE = Path(os.environ.get('MOOD_BOT_DATA_DIR', '~/.local/share/mood-bot')).expanduser()
    ENV_PATH = Path(os.environ.get('MOOD_BOT_ENV_FILE', '.env')).expanduser()
    DATA_PATH = Path(os.environ.get('MOOD_BOT_LOG_PATH', BASE / 'mood_log.json')).expanduser()
    STATE_PATH = Path(os.environ.get('MOOD_BOT_STATE_PATH', BASE / 'state.json')).expanduser()
    CHART_PATH = Path(os.environ.get('MOOD_BOT_CHART_PATH', BASE / 'mood_chart.png')).expanduser()
    TZ = ZoneInfo(os.environ.get('MOOD_BOT_TIMEZONE', 'UTC'))
    PROMPT_TIME = parse_prompt_time(os.environ.get('MOOD_BOT_PROMPT_TIME', '19:00'))
    MESSAGES = load_messages(os.environ.get('MOOD_BOT_LOCALE', 'en'), os.environ.get('MOOD_BOT_MESSAGES_FILE'))


configure_from_env()


def load_env(path: Path = ENV_PATH) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return default
    except json.JSONDecodeError:
        backup = path.with_suffix(path.suffix + f'.bad-{datetime.now(TZ).strftime("%Y%m%d%H%M%S")}')
        path.replace(backup)
        return default


def write_json_atomic(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    tmp.replace(path)


def console_text(value: str) -> str:
    encoding = sys.stdout.encoding or 'utf-8'
    return value.encode(encoding, errors='backslashreplace').decode(encoding)


def parse_allowed_users() -> set[int]:
    raw = os.environ.get('DISCORD_ALLOWED_USERS', '')
    ids = set()
    for part in raw.replace(';', ',').split(','):
        part = part.strip()
        if part.isdigit():
            ids.add(int(part))
    return ids


def parse_entry_date(entry: dict):
    if entry.get('date_jst'):
        try:
            return datetime.fromisoformat(entry['date_jst']).date()
        except ValueError:
            pass
    raw = entry.get('date')
    if raw:
        for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d'):
            try:
                return datetime.strptime(raw, fmt).date()
            except ValueError:
                continue
    return None


def load_moods() -> list[dict]:
    data = read_json(DATA_PATH, [])
    return data if isinstance(data, list) else []


def save_mood(score: int, user: discord.User | discord.Member, interaction: discord.Interaction) -> tuple[list[dict], bool]:
    moods = load_moods()
    now = datetime.now(TZ)
    today = now.date().isoformat()
    updated = False
    for entry in moods:
        if entry.get('source') == 'mood-bot' and str(entry.get('user_id')) == str(user.id) and entry.get('date_jst', '').startswith(today):
            entry.update({
                'date': now.strftime('%Y-%m-%d %H:%M:%S'),
                'date_jst': now.isoformat(timespec='seconds'),
                'mood_score': score,
                'user_id': str(user.id),
                'user_name': str(user),
                'source': 'mood-bot',
                'message_id': str(interaction.message.id) if interaction.message else None,
            })
            updated = True
            break
    if not updated:
        moods.append({
            'date': now.strftime('%Y-%m-%d %H:%M:%S'),
            'date_jst': now.isoformat(timespec='seconds'),
            'mood_score': score,
            'user_id': str(user.id),
            'user_name': str(user),
            'source': 'mood-bot',
            'message_id': str(interaction.message.id) if interaction.message else None,
        })
    write_json_atomic(DATA_PATH, moods)
    return moods, updated


def recent_scores(moods: list[dict], days: int = 30) -> list[tuple[str, int]]:
    points = []
    cutoff = datetime.now(TZ).date().toordinal() - days + 1
    for entry in moods:
        d = parse_entry_date(entry)
        try:
            score = int(entry.get('mood_score'))
        except (TypeError, ValueError):
            continue
        if d and d.toordinal() >= cutoff and 0 <= score <= 10:
            points.append((d.isoformat(), score))
    points.sort(key=lambda x: x[0])
    return points


def stats_text(points: list[tuple[str, int]], messages: dict[str, str] | None = None) -> str:
    messages = messages or MESSAGES
    if not points:
        return messages['no_records']
    vals = [v for _, v in points]
    avg = sum(vals) / len(vals)
    last7 = vals[-7:]
    avg7 = sum(last7) / len(last7)
    latest_date, latest = points[-1]
    best = max(vals)
    low = min(vals)
    return messages['stats'].format(
        count=len(vals), latest=latest, latest_date=latest_date,
        average_7=avg7, average=avg, low=low, high=best,
    )


def png_chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)


def save_png(path: Path, width: int, height: int, pixels: list[list[tuple[int, int, int]]]) -> None:
    raw = bytearray()
    for row in pixels:
        raw.append(0)
        for r, g, b in row:
            raw.extend((r, g, b))
    data = b'\x89PNG\r\n\x1a\n'
    data += png_chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
    data += png_chunk(b'IDAT', zlib.compress(bytes(raw), 9))
    data += png_chunk(b'IEND', b'')
    path.write_bytes(data)


def draw_line(pixels, x0, y0, x1, y1, color):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    x, y = x0, y0
    while True:
        if 0 <= y < len(pixels) and 0 <= x < len(pixels[0]):
            pixels[y][x] = color
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x += sx
        if e2 <= dx:
            err += dx
            y += sy


def draw_rect(pixels, x0, y0, x1, y1, color):
    h = len(pixels)
    w = len(pixels[0])
    for y in range(max(0, y0), min(h, y1 + 1)):
        for x in range(max(0, x0), min(w, x1 + 1)):
            pixels[y][x] = color


FONT_5X7 = {
    '0': ('111', '101', '101', '101', '101', '101', '111'),
    '1': ('010', '110', '010', '010', '010', '010', '111'),
    '2': ('111', '001', '001', '111', '100', '100', '111'),
    '3': ('111', '001', '001', '111', '001', '001', '111'),
    '4': ('101', '101', '101', '111', '001', '001', '001'),
    '5': ('111', '100', '100', '111', '001', '001', '111'),
    '6': ('111', '100', '100', '111', '101', '101', '111'),
    '7': ('111', '001', '001', '010', '010', '010', '010'),
    '8': ('111', '101', '101', '111', '101', '101', '111'),
    '9': ('111', '101', '101', '111', '001', '001', '111'),
    '-': ('000', '000', '000', '111', '000', '000', '000'),
    '/': ('001', '001', '001', '010', '100', '100', '100'),
}


def draw_text(pixels, x: int, y: int, text: str, color, scale: int = 2) -> int:
    cursor = x
    for char in text:
        glyph = FONT_5X7.get(char)
        if glyph is None:
            cursor += 4 * scale
            continue
        for row_index, row in enumerate(glyph):
            for col_index, bit in enumerate(row):
                if bit == '1':
                    draw_rect(
                        pixels,
                        cursor + col_index * scale,
                        y + row_index * scale,
                        cursor + (col_index + 1) * scale - 1,
                        y + (row_index + 1) * scale - 1,
                        color,
                    )
        cursor += (len(glyph[0]) + 1) * scale
    return cursor - x


def mood_weekday(raw_date: str) -> int | None:
    try:
        return datetime.fromisoformat(raw_date).weekday()
    except (TypeError, ValueError):
        return None


def mood_label_color(raw_date: str) -> tuple[int, int, int]:
    weekday = mood_weekday(raw_date)
    if weekday == 5:
        return (56, 189, 248)
    if weekday == 6:
        return (244, 114, 182)
    return (71, 85, 105)


def mood_bar_color(raw_date: str) -> tuple[int, int, int]:
    weekday = mood_weekday(raw_date)
    if weekday == 5:
        return (186, 230, 253)
    if weekday == 6:
        return (251, 183, 212)
    return (220, 225, 230)


def mood_date_label(raw_date: str) -> str:
    try:
        d = datetime.fromisoformat(raw_date).date()
        return f'{d.month:02d}/{d.day:02d}'
    except ValueError:
        return raw_date[-5:]


def tick_indices(count: int, max_ticks: int = 6) -> list[int]:
    if count <= 0:
        return []
    if count <= max_ticks:
        return list(range(count))
    return sorted({round(i * (count - 1) / (max_ticks - 1)) for i in range(max_ticks)})


def generate_chart(points: list[tuple[str, int]], path: Path | None = None) -> Path:
    path = path or CHART_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    width, height = 900, 420
    bg = (248, 250, 252)
    axis = (71, 85, 105)
    grid = (226, 232, 240)
    line = (14, 165, 233)
    dot = (244, 114, 182)
    pixels = [[bg for _ in range(width)] for _ in range(height)]
    left, right, top, bottom = 60, 35, 35, 55
    plot_w = width - left - right
    plot_h = height - top - bottom
    for score in range(0, 11):
        y = top + round((10 - score) / 10 * plot_h)
        draw_line(pixels, left, y, width - right, y, grid if score not in (0, 10) else axis)
    draw_line(pixels, left, top, left, height - bottom, axis)
    draw_line(pixels, left, height - bottom, width - right, height - bottom, axis)
    if not points:
        save_png(path, width, height, pixels)
        return path
    shown = points[-30:]
    n = len(shown)
    coords = []
    for i, (raw_date, score) in enumerate(shown):
        x = left + round((plot_w * i / max(1, n - 1)))
        y = top + round((10 - score) / 10 * plot_h)
        coords.append((x, y, score))
        bar_w = max(6, min(18, plot_w // max(1, n) // 2))
        draw_rect(
            pixels,
            x - bar_w,
            y,
            x + bar_w,
            height - bottom - 1,
            mood_bar_color(raw_date),
        )
    for (x0, y0, _), (x1, y1, _) in zip(coords, coords[1:]):
        for off in (-1, 0, 1):
            draw_line(pixels, x0, y0 + off, x1, y1 + off, line)
    for x, y, _ in coords:
        draw_rect(pixels, x - 4, y - 4, x + 4, y + 4, dot)
    label_y = height - bottom + 13
    for index in tick_indices(n):
        x, _, _ = coords[index]
        label = mood_date_label(shown[index][0])
        text_width = len(label) * 8
        draw_text(
            pixels,
            x - text_width // 2,
            label_y,
            label,
            mood_label_color(shown[index][0]),
        )
    save_png(path, width, height, pixels)
    return path


class MoodView(discord.ui.View):
    def __init__(self, allowed_users: set[int], messages: dict[str, str] | None = None):
        super().__init__(timeout=None)
        self.allowed_users = allowed_users
        self.messages = messages or MESSAGES
        for score in range(11):
            self.add_item(MoodButton(score, allowed_users, self.messages))


class MoodButton(discord.ui.Button):
    def __init__(self, score: int, allowed_users: set[int], messages: dict[str, str]):
        style = discord.ButtonStyle.danger if score <= 3 else discord.ButtonStyle.primary if score <= 7 else discord.ButtonStyle.success
        super().__init__(label=str(score), style=style, custom_id=f'mood:{score}', row=score // 5)
        self.score = score
        self.allowed_users = allowed_users
        self.messages = messages

    async def callback(self, interaction: discord.Interaction):
        if self.allowed_users and interaction.user.id not in self.allowed_users:
            await interaction.response.send_message(self.messages['unauthorized'], ephemeral=True)
            return
        moods, updated = save_mood(self.score, interaction.user, interaction)
        points = recent_scores(moods, 30)
        chart = generate_chart(points)
        status = self.messages['updated'] if updated else self.messages['recorded']
        text = f"{status} {self.messages['today_mood'].format(score=self.score)}\n{stats_text(points, self.messages)}"
        await interaction.response.send_message(text, file=discord.File(chart, filename='mood_chart.png'))


class MoodBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(command_prefix='!mood-', intents=intents)
        self.allowed_users = parse_allowed_users()
        self.messages = MESSAGES
        self.channel_id = int(os.environ.get('DISCORD_HOME_CHANNEL_THREAD_ID') or os.environ.get('DISCORD_HOME_CHANNEL') or '0')
        self.add_view(MoodView(self.allowed_users, self.messages))

    async def setup_hook(self):
        self.daily_prompt.start()

    async def on_ready(self):
        print(f'mood bot ready as {self.user} channel={self.channel_id}', flush=True)

    async def mood_channel(self):
        channel = self.get_channel(self.channel_id)
        if channel is None:
            channel = await self.fetch_channel(self.channel_id)
        return channel

    async def send_prompt(self, force: bool = False):
        if not self.channel_id:
            raise RuntimeError('DISCORD_HOME_CHANNEL_THREAD_ID or DISCORD_HOME_CHANNEL is required')
        state = read_json(STATE_PATH, {})
        today = datetime.now(TZ).date().isoformat()
        if not force and state.get('last_prompt_date') == today:
            return False
        channel = await self.mood_channel()
        await channel.send(self.messages['prompt'], view=MoodView(self.allowed_users, self.messages))
        state['last_prompt_date'] = today
        state['last_prompt_at_jst'] = datetime.now(TZ).isoformat(timespec='seconds')
        write_json_atomic(STATE_PATH, state)
        return True

    @tasks.loop(minutes=1)
    async def daily_prompt(self):
        now = datetime.now(TZ)
        if now.time() >= PROMPT_TIME:
            try:
                sent = await self.send_prompt(force=False)
                if sent:
                    print(f'sent daily mood prompt for {now.date().isoformat()}', flush=True)
            except Exception as exc:
                print(f'failed to send daily mood prompt: {exc!r}', flush=True)

    @daily_prompt.before_loop
    async def before_daily_prompt(self):
        await self.wait_until_ready()


async def main():
    load_env()
    configure_from_env()
    if os.environ.get('MOOD_BOT_SELF_TEST') == '1':
        moods = load_moods()
        points = recent_scores(moods, 30)
        chart = generate_chart(points)
        print(console_text(stats_text(points)))
        print(chart)
        return
    token = os.environ.get('DISCORD_BOT_TOKEN')
    if not token:
        raise RuntimeError('DISCORD_BOT_TOKEN is required')
    bot = MoodBot()
    await bot.start(token)


if __name__ == '__main__':
    asyncio.run(main())
