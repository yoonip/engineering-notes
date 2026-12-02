from itertools import permutations
import unittest

from tlb_shootdown import Entry, Machine, Scope, Shootdown, inspect_retirement


VIEW = Entry("view", 7)


def primed_machine(harts: int = 2) -> Machine:
    machine = Machine(harts, {VIEW: "old", Entry("view", 9): "peer"})
    for hart in range(harts):
        machine.translate(hart, "view", 7)
        machine.translate(hart, "view", 9)
    return machine


class ShootdownTest(unittest.TestCase):
    def test_single_hart_publication_does_not_invalidate(self):
        machine = primed_machine(1)
        machine.publish_remap(VIEW, "new")
        self.assertEqual(machine.translate(0, "view", 7), "old")
        machine.invalidate(0, Scope("view", 7))
        self.assertEqual(machine.translate(0, "view", 7), "new")
        self.assertEqual(machine.caches[0][Entry("view", 9)], "peer")

    def test_four_scopes_and_numeric_asid_zero(self):
        page_0, page_7, other_7 = Entry("p", 0), Entry("p", 7), Entry("q", 7)
        global_entry = Entry("kernel", None)
        rows = {page_0: "p0", page_7: "p7", other_7: "q7", global_entry: "g"}
        cases = (
            (Scope("p", 7), {page_0, other_7, global_entry}),
            (Scope(None, 7), {page_0, global_entry}),
            (Scope("p", None), {other_7, global_entry}),
            (Scope(None, None), set()),
            (Scope(None, 0), {page_7, other_7, global_entry}),
            (Scope("kernel", 7), set(rows)),
            (Scope("kernel", None), {page_0, page_7, other_7}),
        )
        for scope, expected in cases:
            with self.subTest(scope=scope):
                machine = Machine(1, rows)
                for page, asid in (("p", 0), ("p", 7), ("q", 7), ("kernel", 9)):
                    machine.translate(0, page, asid)
                machine.invalidate(0, scope)
                self.assertEqual(set(machine.caches[0]), expected)

    def test_acknowledgement_requires_that_harts_flush(self):
        machine = primed_machine()
        old = machine.publish_remap(VIEW, "new")
        batch = Shootdown(machine, Scope("view", 7), {0, 1})
        batch.flush(0)
        batch.acknowledge(0)
        with self.assertRaisesRegex(RuntimeError, "matching local"):
            batch.acknowledge(1)
        self.assertFalse(inspect_retirement(machine, batch, old))
        self.assertEqual(machine.cached_by(old), (1,))

    def test_wrong_scope_has_metadata_reference_after_completion(self):
        machine = primed_machine()
        old = machine.publish_remap(VIEW, "new")
        batch = Shootdown(machine, Scope("view", 9), {0, 1})
        for hart in (0, 1):
            batch.flush(hart)
            batch.acknowledge(hart)
        self.assertTrue(batch.complete)
        with self.assertRaisesRegex(RuntimeError, "still has a reference"):
            inspect_retirement(machine, batch, old)

    def test_unselected_hart_and_other_live_mapping_are_detected(self):
        for add_alias in (False, True):
            with self.subTest(add_alias=add_alias):
                machine = primed_machine()
                targets = {0, 1} if add_alias else {0}
                if add_alias:
                    machine.mappings[Entry("alias", 7)] = "old"
                old = machine.publish_remap(VIEW, "new")
                batch = Shootdown(machine, Scope("view", 7), targets)
                for hart in targets:
                    batch.flush(hart)
                    batch.acknowledge(hart)
                with self.assertRaisesRegex(RuntimeError, "still has a reference"):
                    inspect_retirement(machine, batch, old)

    def test_all_valid_two_hart_interleavings(self):
        events = ("flush0", "ack0", "flush1", "ack1")
        schedules = stable_prefixes = incomplete_prefixes = 0
        for order in permutations(events):
            if any(order.index(f"ack{h}") < order.index(f"flush{h}") for h in (0, 1)):
                continue
            schedules += 1
            machine = primed_machine()
            old = machine.publish_remap(VIEW, "new")
            batch = Shootdown(machine, Scope("view", 7), {0, 1})
            for prefix_size in range(5):
                self.assertEqual(inspect_retirement(machine, batch, old), prefix_size == 4)
                prefix = order[:prefix_size]
                expected_holders = tuple(h for h in (0, 1) if f"flush{h}" not in prefix)
                self.assertEqual(machine.cached_by(old), expected_holders)
                if prefix_size == 4:
                    stable_prefixes += 1
                    break
                incomplete_prefixes += 1
                action, hart = order[prefix_size][:-1], int(order[prefix_size][-1])
                (batch.flush if action == "flush" else batch.acknowledge)(hart)
            for hart in (0, 1):
                self.assertEqual(machine.translate(hart, "view", 7), "new")
                self.assertEqual(machine.caches[hart][Entry("view", 9)], "peer")
        self.assertEqual((schedules, stable_prefixes, incomplete_prefixes), (6, 6, 24))


if __name__ == "__main__":
    unittest.main()
