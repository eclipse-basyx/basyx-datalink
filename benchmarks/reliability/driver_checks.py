# SPDX-FileCopyrightText: 2026 the Eclipse BaSyx Authors
# SPDX-License-Identifier: MIT

"""Checks run in the pinned driver image without any live services."""

import json
import unittest
from unittest.mock import Mock, patch

import sustain


class Driver(unittest.TestCase):
    def test_outage_and_fresh_values(self):
        old = sustain.Trial(1)
        fresh = sustain.Trial(1, old)
        old.sent[0], fresh.sent[0] = 100, 200
        for stamp, status in [(100, 503), (200, 204), (100, 204)]:
            fresh.record(
                {
                    "Path": sustain.PATHS[0],
                    "Value": json.loads(sustain.payload(0, stamp))["value"],
                    "Status": status,
                    "At": old.end + 2 * sustain.NS,
                }
            )
        self.assertEqual((old.failed, old.tail, old.foreign), (1, 1, 0))
        self.assertEqual((fresh.failed, sum(fresh.confirmed), fresh.foreign), (0, 1, 0))

    def test_publisher_error(self):
        pub = Mock()
        pub.send.side_effect = [Mock(), RuntimeError("disconnected")]
        with patch.object(sustain, "emit") as emit, self.assertRaises(RuntimeError):
            sustain.Trial(1).send(pub)
        emit.assert_called_once_with(
            "input_error", sent=1, scheduled=1000, error="disconnected"
        )


if __name__ == "__main__":
    unittest.main()
