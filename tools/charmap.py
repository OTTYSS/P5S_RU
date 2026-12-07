# The translation stores Cyrillic in the Latin Extended-A block (U+0100..U+0141), in alphabet order with Ё/ё
# included, and ships a font whose glyphs at those code points are Cyrillic letters.
UPPER = 'АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ'
LOWER = 'абвгдеёжзийклмнопрстуфхцчшщъыьэюя'
TABLE = {0x100 + i: c for i, c in enumerate(UPPER)}          # code point in the game text -> Cyrillic letter
TABLE.update({0x121 + i: c for i, c in enumerate(LOWER)})
