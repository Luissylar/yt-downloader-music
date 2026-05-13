"""
Script de instalación para YouTube Music Downloader
Permite empaquetar la aplicación
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="youtube-music-downloader",
    version="1.0.0",
    author="Sylar",
    author_email="",
    description="Una aplicación completa para descargar música de YouTube Music",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/tuusuario/youtube-music-downloader",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "Topic :: Multimedia :: Sound/Audio",
    ],
    python_requires=">=3.8",
    install_requires=[
        "yt-dlp>=2026.3.17",
        "customtkinter>=5.2.2",
        "mutagen>=1.46.0",
    ],
    entry_points={
        "console_scripts": [
            "youtube-music-downloader=app:main",
        ],
    },
)
