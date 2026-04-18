import PyInstaller.__main__
import os
from memex.config import BASE_DIR, UI_DIR

def build():
    print("Building Memex Executable...")
    PyInstaller.__main__.run([
        'memex/app.py',
        '--name=memex_app',
        '-y',
        '--windowed',
        '--onedir', 
        f'--add-data={UI_DIR};ui',
        '--hidden-import=pypdf',
        '--hidden-import=watchdog',
        '--hidden-import=chromadb.telemetry.product.posthog',
        '--hidden-import=pydantic.deprecated.decorator',
        '--collect-all=chromadb',
        '--collect-all=pydantic',
        '--collect-all=sentence_transformers',
    ])
    print("Build complete! Check the dist/memex_app/ folder for memex_app.exe.")

if __name__ == "__main__":
    build()
