# Splits the translation into work packages for proofreading agents.
# Story dialogue goes in whole, scene by scene, with the speaker taken from the game data.
# Tables without a speaker field are filtered to lines that carry gender-marked Russian forms (plus neighbours).
import collections, json, os, re, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textmodel import ESC, HEADER, PLACE, load, ru_text

SPEAKERS = {
    0: 'Joker (m)', 1: 'Ryuji (m)', 2: 'Morgana (m)', 3: 'Ann (f)', 4: 'Yusuke (m)', 5: 'Makoto (f)', 6: 'Haru (f)',
    7: 'Futaba (f)', 10: 'Sophia (f)', 11: 'Zenkichi (m)', 12: 'Morgana? (m)', 13: 'Ryuji (m)', 14: 'Morgana (m)',
    15: 'Ann (f)', 16: 'Yusuke (m)', 17: 'Makoto (f)', 18: 'Haru (f)', 19: 'Futaba (f)', 20: 'Sophia (f)',
    21: 'Zenkichi (m)', 82: 'Sojiro (m)', 83: 'Lavenza (f)', 84: 'Haru (f)', 85: 'Futaba (f)', 86: 'Sae (f)',
    102: 'Alice (f)', 103: 'Ango Natsume (m)', 104: 'Mariko (f)', 105: 'Konoe (m)', 106: 'Ichinose (f)',
    107: 'Akane (f)', 108: 'Shadow Alice (f)', 109: 'Shadow Natsume (m)', 110: 'Shadow Mariko (f)',
    114: 'Kaburagi (f)', 115: 'Owada (m)',
}
PAST = re.compile(r'(?<![А-Яа-яЁё])[А-Яа-яЁё]{2,}(?:л|ла|лся|лась)(?![А-Яа-яЁё])')
SHORT = re.compile(r'(?<![А-Яа-яЁё])(?:рад|рада|готов|готова|должен|должна|уверен|уверена|согласен|согласна|прав|права|'
                   r'сам|сама|один|одна|виноват|виновата|нужен|нужна|способен|способна|обязан|обязана|занят|занята|'
                   r'[а-яё]{3,}(?:ан|ана|ен|ена|ён|ят|ята|ут|ута)|такой|такая|какой|какая|'
                   r'придурок|дурак|дура|идиот|идиотка|парень|чувак|старик|мужик|милый|милая|дорогой|дорогая|'
                   r'[а-яё]{3,}(?:ый|ий|ая|яя))(?![А-Яа-яЁё])', re.I)
CHUNK = 600


def show(text):
    """Control codes become {X1} tokens so that they survive a round trip through an editor."""
    return ESC.sub(lambda m: '{' + m.group()[1:] + '}', text)


def main():
    tables = load()
    # table 0, first string field: the names shown on the name plate, addressed by the record field at +10
    names = [tables[0][1].strings[row[0]].decode('utf-8', 'replace') for row in tables[0][1].refs]
    chunks, cur = [], []

    def flush():
        nonlocal cur
        if cur:
            chunks.append(cur); cur = []

    # 1. story dialogue, whole scenes
    for i in sorted(tables):
        tr, te, raw = tables[i]
        if tr.rec_size != 16:
            continue
        scene = []
        for r in range(tr.count):
            u = ru_text(tr.strings[tr.refs[r][0]])
            if not u or u.startswith(PLACE):
                continue
            b, c, d = struct.unpack_from('<HHH', raw, HEADER + r * 16 + 6)
            who = SPEAKERS.get(b, '?' if b == 0xffff else 'speaker #%d' % b)
            if d != 0xffff and d < len(names) and names[d] and not names[d].startswith(PLACE):
                who = '%s, shown as "%s"' % (who, names[d]) if b != 0xffff else '"%s"' % names[d]
            scene.append(('%d/%d/0' % (i, r), who, te.strings[te.refs[r][0]].decode('utf-8', 'replace'), u))
        if sum(len(items) for _, items in cur) + len(scene) > CHUNK:
            flush()
        if scene:
            cur.append(('scene %d' % i, scene))
    flush()
    story = len(chunks)

    # 2. tables without a speaker: only lines with gender-marked forms, with one neighbour on each side
    for i in (40, 24, 32, 48, 8168, 8178):
        tr, te, raw = tables[i]
        real = []
        for r in range(tr.count):
            u = ru_text(tr.strings[tr.refs[r][0]])
            if u and not u.startswith(PLACE) and u != '\x1bZ':
                real.append((r, u))
        marked = {k for k, (r, u) in enumerate(real) if PAST.search(u) or SHORT.search(u)}
        keep = sorted({j for k in marked for j in (k - 1, k, k + 1) if 0 <= j < len(real)})
        block, last = [], None
        for k in keep:
            r, u = real[k]
            if last is not None and k != last + 1:
                block.append(None)                     # gap marker: the lines are not adjacent
            block.append(('%d/%d/0' % (i, r), '?', te.strings[te.refs[r][0]].decode('utf-8', 'replace'), u))
            last = k
        print('table %d: real %d, marked %d, sent with neighbours %d' % (i, len(real), len(marked), len(keep)))
        for start in range(0, len(block), CHUNK):
            chunks.append([('table %d (speaker unknown, infer from the English line and context)' % i, block[start:start + CHUNK])])

    for n, chunk in enumerate(chunks):
        lines, count = [], 0
        for title, items in chunk:
            lines.append('### ' + title)
            for item in items:
                if item is None:
                    lines.append('---'); continue
                ident, who, en, ru = item
                lines += ['[%s] %s' % (ident, who), 'EN: ' + show(en).replace('\n', ' / '), 'RU: ' + show(ru).replace('\n', ' / '), '']
                count += 1
        open('chunks/chunk_%02d.txt' % n, 'w', encoding='utf-8').write('\n'.join(lines))
        print('chunk %02d: %s, %d lines, %d KB' % (n, 'story' if n < story else 'chatter', count, len('\n'.join(lines).encode('utf-8')) // 1024))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    main()
