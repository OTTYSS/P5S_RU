# Brings proper names of the translation to one spelling (the most frequent one in the translation itself).
# Usage: python -I names.py <build dir to read> <patch file to write>
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textmodel import PLACE, load, ru_text

L = r'(?<![А-Яа-яЁё])'
# (pattern, replacement, English word that must be present in the original line, or None)
RULES = [
    (L + r'(?:Дзенкичи|Дзэнкичи|Зенкичи|Дзенкити|Зенкити|Зэнкити|Зэнкичи)', 'Дзэнкити', 'Zenkichi'),
    (L + r'дзэнкичи', 'Дзэнкити', 'Zenkichi'),
    (L + r'Сенда(?=[йяеюё])', 'Сэнда', 'Sendai'),
    (L + r'Такеми', 'Такэми', 'Takemi'),
    (L + r'Хиодо', 'Хёдо', 'Hyodo'),
    (L + r'(?:Юсуке|Юске)', 'Юсукэ', 'Yusuke'),
    (L + r'Соджиро', 'Содзиро', 'Sojiro'),
    (L + r'(?:Тенмбото|Тенбото)', 'Тэнбото', 'Tenboto'),
    (L + r'(?:Ичиносе|Итиносе|Итиносэ)', 'Ичиносэ', 'Ichinose'),
    (L + r'Коное', 'Коноэ', 'Konoe'),
    (L + r'Нацуме', 'Нацумэ', 'Natsume'),
    (L + r'Акане', 'Аканэ', 'Akane'),
    (L + r'Лавенц', 'Лавенз', 'Lavenza'),
    (L + r'Хасегав', 'Хасэгав', 'Hasegawa'),
    (L + r'Нииджим', 'Ниидзим', 'Niijima'),
    (L + r'Хираги', 'Хиираги', 'Hiiragi'),
    (L + r'(?:ЛеБлан|Лебланк)', 'Леблан', 'Leblanc'),
    (L + r'(?:Медиче|Медичи|Мэдисс|Мэдис|Мадикке|Мадикэ|Мадич(?!че))[а-яё]*', 'Мадичче', 'Madicce'),
    (r'(?<![A-Za-z])Madicce(?![A-Za-z])', 'Мадичче', 'Madicce'),
    (r'Крепость-Тюрьма', 'Тюремная Крепость', 'Prison Keep'),
    (r'Крепости-Тюрьм[еы]', 'Тюремной Крепости', 'Prison Keep'),
    (r'Крепость-Тюрьму', 'Тюремную Крепость', 'Prison Keep'),
    (r'Крепостью-Тюрьмой', 'Тюремной Крепостью', 'Prison Keep'),
    (L + r'Рамэн', 'Рамен', None),
    (L + r'Марика(?![а-яё])', 'Марико', 'Mariko'),
    (L + r'ЕММА', 'ЭММА', 'EMMA'),
    (r'(?<=[а-яё])-чан(?![а-яё])', '-тян', None),
]


def fix(text, en):
    for pattern, repl, need in RULES:
        if need is None or need in en:
            text = re.sub(pattern, repl, text)
    return text


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    tables = load(sys.argv[1])
    out, per_rule = [], {}
    for i, (tr, te, raw) in tables.items():
        for r in range(tr.count):
            for c in range(len(tr.fields)):
                u = ru_text(tr.strings[tr.refs[r][c]])
                if not u or u.startswith(PLACE):
                    continue
                new = fix(u, te.strings[te.refs[r][c]].decode('utf-8', 'replace'))
                if new != u:
                    out.append({'table': i, 'rec': r, 'col': c, 'text': new})
    json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('strings with a name brought to one spelling:', len(out))
