import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from downloader import MusicDownloader


class FakeYoutubeDL:
    calls = 0
    create_file = False

    def __init__(self, options):
        self.options = options

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def extract_info(self, url, download):
        type(self).calls += 1
        filepath = Path(
            self.options["outtmpl"].replace("%(title)s.%(ext)s", "Track.mp3")
        )
        if type(self).create_file and type(self).calls > 1:
            filepath.write_bytes(b"audio")

        info = {"filepath": str(filepath)}
        for hook in self.options.get("postprocessor_hooks", []):
            hook({"status": "finished", "info_dict": info})
        return info


class MusicDownloaderTests(unittest.TestCase):
    def setUp(self):
        FakeYoutubeDL.calls = 0
        FakeYoutubeDL.create_file = False
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

    def test_retries_when_downloaded_file_is_missing(self):
        FakeYoutubeDL.create_file = True
        downloader = MusicDownloader()

        with patch("downloader.YoutubeDL", FakeYoutubeDL):
            success = downloader.download(
                "https://youtu.be/abcdefghijk",
                self.temp_dir.name,
                {"extension": "mp3", "codec": "mp3"},
            )

        self.assertTrue(success)
        self.assertEqual(FakeYoutubeDL.calls, 2)
        self.assertEqual(downloader.last_download_path.name, "Track.mp3")
        self.assertGreater(downloader.last_download_path.stat().st_size, 0)
        self.assertIsNone(downloader.last_download_error)
        self.assertFalse(downloader.is_downloading)

    def test_fails_after_retry_if_file_is_still_missing(self):
        downloader = MusicDownloader()

        with patch("downloader.YoutubeDL", FakeYoutubeDL):
            success = downloader.download(
                "https://youtu.be/abcdefghijk",
                self.temp_dir.name,
                {"extension": "mp3", "codec": "mp3"},
            )

        self.assertFalse(success)
        self.assertEqual(FakeYoutubeDL.calls, 2)
        self.assertIsNone(downloader.last_download_path)
        self.assertIsNotNone(downloader.last_download_error)
        self.assertFalse(downloader.is_downloading)


if __name__ == "__main__":
    unittest.main()
