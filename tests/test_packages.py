import importlib.util
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


class PackagesTest(unittest.TestCase):
    def test_installs_with_running_interpreter(self):
        boto3 = MagicMock()
        spec = importlib.util.spec_from_file_location(
            'packages_handler', Path(__file__).parents[1] / 'packages' / 'packages.py'
        )
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {'boto3': boto3}):
            spec.loader.exec_module(module)

        with (
            patch.dict(os.environ, {'USE1': 'use1', 'USE2': 'use2', 'USW2': 'usw2'}),
            patch.object(sys, 'executable', '/var/lang/bin/python3.13'),
            patch.object(module.shutil, 'which', return_value='/opt/python/bin/uv'),
            patch.object(module.os, 'system'),
            patch.object(module.os, 'walk', return_value=[]),
            patch.object(module.zipfile, 'ZipFile'),
            patch.object(module.subprocess, 'run') as run,
        ):
            module.handler({}, None)

        install_calls = [call.args[0] for call in run.call_args_list if 'install' in call.args[0]]
        self.assertTrue(install_calls)
        for command in install_calls:
            self.assertEqual(command[command.index('--python') + 1], '/var/lang/bin/python3.13')


if __name__ == '__main__':
    unittest.main()
