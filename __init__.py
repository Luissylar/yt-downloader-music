"""
YouTube Music Downloader
Una aplicación completa para descargar música de YouTube Music

version: 1.0.0
author: Sylar
license: MIT
"""

__version__ = "1.0.0"
__author__ = "Sylar"
__license__ = "MIT"

from .downloader import MusicDownloader
from .utils import Utils

__all__ = ["MusicDownloader", "Utils"]
