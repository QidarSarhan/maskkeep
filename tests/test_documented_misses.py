"""Fictional samples for documented scanner misses."""
import json
import unittest

import test_maskkeep


class DocumentedMissesTests(unittest.TestCase):
    cli = test_maskkeep.MaskkeepTests.cli

    def assert_no_findings(self, data):
        result = self.cli('scan', '-', '--format', 'json', '--fail-on-find', data=data)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {'findings': [], 'count': 0})

    def test_password_assignment(self):
        self.assert_no_findings(b'password=Fictional!Orchid7')

    def test_opaque_bearer_token(self):
        self.assert_no_findings(b'Authorization: Bearer FictionalOpaqueToken7vQr')

    def test_unprefixed_aws_secret_access_key(self):
        value = b'FictionalKeyAbCdEf7x' * 2
        self.assert_no_findings(b'AWS_SECRET_ACCESS_KEY=' + value)


if __name__ == '__main__':
    unittest.main()
