
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.gameplay.rights_checker import verify_clip
from src.gameplay.clip_validator import validate_clip

ROOT = Path(__file__).resolve().parents[2]


class RightsCheckerTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory(dir=ROOT)
        self.video = Path(self.temp_dir.name) / "test.mp4"
        self.video.write_bytes(b"test video")

        self.clip = {
            "file": str(self.video.relative_to(ROOT)),
            "source": "original",
            "recorded_by_you": True
        }

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_valid_original_clip(self):
        result, message = verify_clip(self.clip)
        self.assertTrue(result)

    def test_missing_video_file(self):
        clip = dict(self.clip)
        clip["file"] = "missing.mp4"

        result, message = verify_clip(clip)
        self.assertFalse(result)

    def test_path_outside_project(self):
        clip = dict(self.clip)
        clip["file"] = str(Path(tempfile.gettempdir()) / "outside.mp4")

        result, message = verify_clip(clip)
        self.assertFalse(result)

    def test_original_ownership_not_confirmed(self):
        clip = dict(self.clip)
        clip["recorded_by_you"] = False

        result, message = verify_clip(clip)
        self.assertFalse(result)

    def licensed_clip(self):
        clip = dict(self.clip)
        clip.update({
            "source": "licensed",
            "license_url": "https://example.com/license",
            "license_name": "Test License",
            "rights_confirmed": True,
            "commercial_use_allowed": True,
            "attribution_required": False,
            "attribution_text": ""
        })
        return clip

    def test_valid_licensed_clip(self):
        result, message = verify_clip(self.licensed_clip())
        self.assertTrue(result)

    def test_missing_license_url(self):
        clip = self.licensed_clip()
        clip["license_url"] = ""

        result, message = verify_clip(clip)
        self.assertFalse(result)

    def test_missing_license_name(self):
        clip = self.licensed_clip()
        clip["license_name"] = ""

        result, message = verify_clip(clip)
        self.assertFalse(result)

    def test_rights_not_confirmed(self):
        clip = self.licensed_clip()
        clip["rights_confirmed"] = False

        result, message = verify_clip(clip)
        self.assertFalse(result)

    def test_commercial_use_not_allowed(self):
        clip = self.licensed_clip()
        clip["commercial_use_allowed"] = False

        result, message = verify_clip(clip)
        self.assertFalse(result)

    def test_required_attribution_missing(self):
        clip = self.licensed_clip()
        clip["attribution_required"] = True
        clip["attribution_text"] = ""

        result, message = verify_clip(clip)
        self.assertFalse(result)

    def test_required_attribution_present(self):
        clip = self.licensed_clip()
        clip["attribution_required"] = True
        clip["attribution_text"] = "Creator name"

        result, message = verify_clip(clip)
        self.assertTrue(result)


class ClipValidatorTests(unittest.TestCase):

    def setUp(self):
        self.clip = {
            "file": "test.mp4",
            "source": "original",
            "scene_type": "action",
            "verified": False
        }

    @patch("src.gameplay.clip_validator.get_video_metadata")
    def test_valid_video(self, mock_metadata):
        mock_metadata.return_value = {
            "duration": 30,
            "width": 1280,
            "height": 720
        }

        result, message = validate_clip(self.clip)
        self.assertTrue(result)

    @patch("src.gameplay.clip_validator.get_video_metadata")
    def test_video_too_short(self, mock_metadata):
        mock_metadata.return_value = {
            "duration": 2,
            "width": 1280,
            "height": 720
        }

        result, message = validate_clip(self.clip)
        self.assertFalse(result)

    @patch("src.gameplay.clip_validator.get_video_metadata")
    def test_video_too_long(self, mock_metadata):
        mock_metadata.return_value = {
            "duration": 200,
            "width": 1280,
            "height": 720
        }

        result, message = validate_clip(self.clip)
        self.assertFalse(result)

    def test_unknown_scene_type(self):
        clip = dict(self.clip)
        clip["scene_type"] = "unknown"

        result, message = validate_clip(clip)
        self.assertFalse(result)

    @patch("src.gameplay.clip_validator.get_video_metadata")
    def test_metadata_error(self, mock_metadata):
        mock_metadata.side_effect = RuntimeError("Invalid video")

        result, message = validate_clip(self.clip)
        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main(verbosity=2)
