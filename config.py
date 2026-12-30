import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    DATA_RAW = os.path.join(BASE_DIR, "data", "raw")
    DATA_FILE = os.path.join(BASE_DIR, "data", "clean.pkl")
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024