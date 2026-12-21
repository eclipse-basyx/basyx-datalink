# SPDX-FileCopyrightText: 2026 the Eclipse BaSyx Authors
# SPDX-License-Identifier: MIT

import unittest

from hot import COUNT, COUNTERS, NS, PERIOD, summarize


class Ordered(unittest.TestCase):
    def setUp(self):
        sent = [1 + i * PERIOD for i in range(COUNT)]
        self.inp = {
            "kind": "inputs",
            "start": 1,
            "sent": sent,
            "arrivals": sent.copy(),
            "errors": 0,
            "lost": False,
        }
        self.writes = [[i, t + PERIOD, 204] for i, t in enumerate(sent)]
        self.state = dict.fromkeys(COUNTERS, 0)
        self.state.update(
            kind="metrics",
            queue_pending=0,
            queue_oldest_seconds=0,
            writes_oldest_seconds=0,
        )
        self.rows = [
            self.inp,
            self.state.copy(),
            self.state,
            {"kind": "responses", "writes": self.writes},
            {"kind": "final", "correct": True},
        ]

    def result(self):
        data = [{"at": t, "cpu": t, "working": 42} for t in (1, NS)]
        return summarize(self.rows, data, 0, "queued")

    def test_deadlines(self):
        self.writes[-1][1] += NS
        r = self.result()
        self.assertEqual(
            (r["at_end"], r["in_grace"], r["drain_ns"], r["result"]),
            (COUNT - 1, 1, NS, "pass"),
        )
        self.writes[-1][1] += 1
        self.assertEqual(self.result()["first_unmet"], "delivery")
        self.inp["arrivals"][0] = 0
        self.assertEqual(self.result()["result"], "inconclusive")

    def test_order_and_accounting(self):
        self.writes[:2] = self.writes[1::-1]
        self.writes.append(self.writes[1])
        self.writes.append([-1, 1, 204])
        self.writes.append([1, 1, 500])
        self.state["queue_overflows_total"] = 2
        r = self.result()
        self.assertEqual(
            (r["foreign"], r["failed"], r["inversions"], r["repeated"]), (1, 1, 1, 1)
        )
        self.assertEqual(r["counters"]["queue_overflows_total"], 2)

    def test_backlog(self):
        for w in self.writes[40000:]:
            w[1] += 11 * PERIOD
        self.assertEqual(self.result()["first_unmet"], "backlog growth")
        self.state["source_replaced_total"] = 1
        self.assertEqual(self.result()["first_unmet"], "replacement")
