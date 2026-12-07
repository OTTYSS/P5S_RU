# Paths and constants shared by the tools. Paths that depend on the machine come from environment variables:
#   P5S_GAME_DIR    folder of the installed game (the one with game.exe)
#   P5S_BASE_DIR    folder with LINKDATA.BIN and LINKDATA.IDX of the translation release 0.2 (default: base_ru next to the tools)
#   P5S_BACKUP_DIR  where "install" keeps the files it replaces (default: backups next to the tools)
import os

HERE = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = os.environ.get('P5S_GAME_DIR', r'C:\Program Files (x86)\Steam\steamapps\common\P5S')
BASE_DIR = os.environ.get('P5S_BASE_DIR', os.path.join(HERE, 'base_ru'))
BACKUP_DIR = os.environ.get('P5S_BACKUP_DIR', os.path.join(HERE, 'backups'))

GAME_EXE = os.path.join(GAME_DIR, 'game.exe')
ORIG_BIN = os.path.join(GAME_DIR, 'data', 'pd_ww', 'LINKDATA.BIN')
ORIG_IDX = os.path.join(HERE, 'orig_LINKDATA.IDX')          # written by extract_index.py
TARGET_DIR = os.path.join(GAME_DIR, 'update', 'data', 'pd_ww')

# The patches address strings by table, record and column, so they only fit this exact translation build
# (release 0.2, P5S_RU_PC.zip, update/data/pd_ww).
BASE_SHA256 = {
    'LINKDATA.BIN': 'aec69823d77841f5348947e88ed9eec6448f168b79de5b281a37a8237bf8f161',
    'LINKDATA.IDX': '5693725d76f4ca3cc2c96a48b00e83e36f8f36e14db508abc6134c3d2c0ab2f7',
}

# Steam build of game.exe the translation was made for (the same values HexPatcher.ini uses).
EXE_MARKER_OFFSET = 0x80
EXE_MARKER = bytes.fromhex('E319BA')
EXE_INDEX_OFFSET = 0x1970520
INDEX_ENTRIES = 14468
