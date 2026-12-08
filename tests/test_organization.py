import importlib.util
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch


class OrganizationTest(unittest.TestCase):
    def setUp(self):
        self.boto3 = MagicMock()
        spec = importlib.util.spec_from_file_location(
            'organization_handler', Path(__file__).parents[1] / 'organization' / 'organization.py'
        )
        self.module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {'boto3': self.boto3}):
            spec.loader.exec_module(self.module)

        self.clients = {name: MagicMock() for name in ('organizations', 's3', 'ssm', 'cloudformation')}
        self.boto3.client.side_effect = lambda name, **kwargs: self.clients[name]
        self.clients['organizations'].describe_organization.return_value = {'Organization': {'Id': 'o-example'}}
        self.clients['organizations'].get_paginator.return_value.paginate.return_value = [{'Accounts': []}]
        self.clients['ssm'].get_parameter.return_value = {'Parameter': {'Value': 'r-example'}}
        self.clients['cloudformation'].update_stack_set.return_value = {'OperationId': 'operation-id'}

    def test_upload_then_update_stack_set(self):
        calls = MagicMock()
        calls.attach_mock(self.clients['s3'], 's3')
        calls.attach_mock(self.clients['cloudformation'], 'cloudformation')
        with patch.dict(os.environ, {'S3_BUCKET': 'example-bucket'}), patch('builtins.open', mock_open()):
            result = self.module.handler({}, None)

        self.boto3.client.assert_any_call('ssm', region_name='us-east-2')
        self.boto3.client.assert_any_call('cloudformation', region_name='us-east-2')
        self.clients['ssm'].get_parameter.assert_called_once_with(Name='/organization/ou')
        self.assertEqual(calls.mock_calls[0], unittest.mock.call.s3.upload_file(
            '/tmp/organization.yaml', 'example-bucket', 'organization.yaml'
        ))
        self.assertEqual(calls.mock_calls[1], unittest.mock.call.cloudformation.update_stack_set(
            StackSetName='organizations',
            TemplateURL='https://example-bucket.s3.us-east-2.amazonaws.com/organization.yaml',
            DeploymentTargets={'OrganizationalUnitIds': ['r-example']},
            Regions=['us-east-1', 'us-east-2', 'us-west-2'],
            CallAs='DELEGATED_ADMIN'
        ))
        self.assertIn('operation-id', result['body'])

    def test_upload_failure_does_not_update_stack_set(self):
        self.clients['s3'].upload_file.side_effect = RuntimeError('upload failed')
        with patch.dict(os.environ, {'S3_BUCKET': 'example-bucket'}), patch('builtins.open', mock_open()):
            with self.assertRaisesRegex(RuntimeError, 'upload failed'):
                self.module.handler({}, None)
        self.clients['cloudformation'].update_stack_set.assert_not_called()

    def test_stack_set_update_failure_is_raised(self):
        self.clients['cloudformation'].update_stack_set.side_effect = RuntimeError('update failed')
        with patch.dict(os.environ, {'S3_BUCKET': 'example-bucket'}), patch('builtins.open', mock_open()):
            with self.assertRaisesRegex(RuntimeError, 'update failed'):
                self.module.handler({}, None)


if __name__ == '__main__':
    unittest.main()
