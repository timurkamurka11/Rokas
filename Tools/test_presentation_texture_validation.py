"""Regression cases for authored textures that are not full-screen backgrounds."""
import unittest
from pathlib import Path

from asset_validation import validate_png_asset


RUNTIME_TEXTURE_META = """TextureImporter:
  mipmaps:
    enableMipMap: 0
  spriteMode: 0
  alphaUsage: 1
  alphaIsTransparency: 1
  textureType: 0
"""


class PresentationTextureValidationTests(unittest.TestCase):
    def assert_valid_runtime_texture(self, path, width, height, color_type=6):
        self.assertEqual([], validate_png_asset(Path(path), width, height, color_type, RUNTIME_TEXTURE_META))

    def test_vn_icons_and_dialogue_panels_need_not_be_hd(self):
        for path, width, height in (
            ('Controls/VN_Icon_Pause.png', 96, 96),
            ('Dialogue/VN_DialoguePanel_Keiko_Dark.png', 1024, 256),
        ):
            with self.subTest(path=path):
                self.assert_valid_runtime_texture('Assets/Rokas/Art/VN/UI/' + path, width, height)

    def test_weather_mask_need_not_be_hd(self):
        self.assert_valid_runtime_texture('Assets/Rokas/Resources/Weather3/WetGlassDroplets.png', 640, 360)

    def test_bad_runtime_texture_import_is_still_flagged(self):
        for path in ('Art/VN/UI/Controls/Test.png', 'Resources/Weather3/Test.png'):
            with self.subTest(path=path):
                errors = validate_png_asset(
                    Path('Assets/Rokas/' + path), 96, 96, 6,
                    RUNTIME_TEXTURE_META.replace('textureType: 0', 'textureType: 8'))
                self.assertEqual(['Runtime texture must use the default TextureImporter: Test.png'], errors)

    def test_transparency_and_mipmap_settings_are_checked(self):
        path = Path('Assets/Rokas/Art/VN/UI/Dialogue/Test.png')
        self.assertEqual(
            ['Runtime texture must be RGBA: Test.png'],
            validate_png_asset(path, 96, 96, 2, RUNTIME_TEXTURE_META))
        self.assertEqual(
            ['Runtime texture transparency import invalid: Test.png'],
            validate_png_asset(path, 96, 96, 6, RUNTIME_TEXTURE_META.replace('alphaIsTransparency: 1', 'alphaIsTransparency: 0')))
        self.assertEqual(
            ['Runtime texture mipmaps must be OFF: Test.png'],
            validate_png_asset(path, 96, 96, 6, RUNTIME_TEXTURE_META.replace('enableMipMap: 0', 'enableMipMap: 1')))

    def test_runtime_texture_without_meta_still_fails(self):
        errors = validate_png_asset(Path('Assets/Rokas/Resources/Weather3/Test.png'), 96, 96, 6, None)
        self.assertEqual(['Runtime texture missing meta: Test.png'], errors)

    def test_hd_background_is_not_exempted_in_another_folder(self):
        roots = (
            'Assets/Rokas/Art/VN/Backgrounds/Test.png',
            'Assets/Rokas/Art/VN/UI/Backgrounds/Test.png',
            'Assets/Rokas/Resources/Weather3Backup/Test.png',
            'Assets/ThirdParty/Assets/Rokas/Resources/Weather3/Test.png',
        )
        for path in roots:
            with self.subTest(path=path):
                self.assertEqual(
                    ['Background below HD: Test.png'],
                    validate_png_asset(Path(path), 640, 360, 6, RUNTIME_TEXTURE_META))

    def test_absolute_validator_paths_are_supported(self):
        self.assert_valid_runtime_texture(
            '/checkout/Assets/Rokas/Art/VN/UI/Controls/VN_Icon_Pause.png', 96, 96)
