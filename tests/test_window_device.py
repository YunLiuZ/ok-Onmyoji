import os
import tempfile
import unittest

from src.window_device import resolve_pc_launcher


class WindowDeviceTest(unittest.TestCase):
    def test_game_path_resolves_to_sibling_launcher(self):
        with tempfile.TemporaryDirectory() as directory:
            bin_directory = os.path.join(directory, 'bin')
            os.makedirs(bin_directory)
            game = os.path.join(bin_directory, 'onmyoji.exe')
            launcher = os.path.join(directory, 'Launch.exe')
            open(game, 'wb').close()
            open(launcher, 'wb').close()

            self.assertEqual(launcher, resolve_pc_launcher(game))

    def test_game_path_stays_when_launcher_is_missing(self):
        with tempfile.TemporaryDirectory() as directory:
            bin_directory = os.path.join(directory, 'bin')
            os.makedirs(bin_directory)
            game = os.path.join(bin_directory, 'onmyoji.exe')
            open(game, 'wb').close()

            self.assertEqual(game, resolve_pc_launcher(game))


if __name__ == '__main__':
    unittest.main()
