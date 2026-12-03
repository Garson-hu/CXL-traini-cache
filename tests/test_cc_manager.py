"""Tests of the cache manager (system/cc_manager.py) without a server: decisions against the
simulator, and the slot and reference-count handling under delayed completions."""
import os
import random
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "simulator"))
sys.path.insert(0, os.path.join(ROOT, "system"))
from cachesim import Access  # noqa: E402
from cc_manager import (GET_SELF_ADMIT, GET_SELF_BYPASS, KIND_MISS_ADMIT, KIND_MISS_ADMIT_CLIENT, KIND_MISS_BYPASS,  # noqa: E402
                        KIND_MISS_BYPASS_CLIENT, POLICIES, CacheManager, OnlineLookahead)
import cc_verify  # noqa: E402
import crossjob  # noqa: E402


def trace(jobs=3, objects=120, epochs=3, seed=1, overlap=1.0, rates=None):
    """Jobs read seeded permutations of (partly) shared objects; unit sizes; interleaved by time."""
    rng = random.Random(seed)
    out = []
    for j in range(jobs):
        own = int(objects * (1 - overlap))
        objs = list(range(objects - own)) + [objects + j * own + k for k in range(own)]
        dt, t = 1.0 / (rates[j] if rates else 1.0), rng.random()
        for e in range(epochs):
            order = objs[:]
            rng.shuffle(order)
            for o in order:
                out.append(Access(t, j, e, o, 1))
                t += dt * (0.5 + rng.random())
    out.sort()
    return cc_verify.dense(out)


class Decisions(unittest.TestCase):
    def same(self, accesses, cap, delay=0):
        for pol in POLICIES:
            ref, ref_res, _ = cc_verify.reference(accesses, pol, cap)
            got, got_res, mgr = cc_verify.through_manager(accesses, pol, cap, delay=delay)
            self.assertEqual(ref, got, f"{pol}: decisions differ")
            self.assertEqual(ref_res, got_res, f"{pol}: resident sets differ")
            self.assertEqual(mgr.stat["order_mismatches"] + mgr.stat["order_gaps"], 0)

    def test_shared_dataset(self):
        self.same(trace(), 24)

    def test_partial_overlap_and_unequal_rates(self):
        self.same(trace(jobs=4, objects=90, overlap=0.5, rates=[1, 2, 4, 1], seed=7), 30)

    def test_one_job(self):
        self.same(trace(jobs=1, objects=50, epochs=4, seed=3), 10)

    def test_tiny_and_full_capacity(self):
        t = trace(jobs=2, objects=40, seed=5)
        self.same(t, 1)
        self.same(t, 40)

    def test_delayed_completions_do_not_change_decisions(self):
        t = trace(jobs=5, objects=60, epochs=4, seed=11)
        for delay in (1, 7, 40):
            self.same(t, 6, delay=delay)


class DirectBypass(unittest.TestCase):
    """A client may read bypassed objects itself. That changes who reads, never what is decided."""

    def test_decisions_are_those_of_the_centralized_path_and_of_the_simulator(self):
        t = trace(jobs=4, objects=90, overlap=0.5, rates=[1, 2, 4, 1], seed=7)
        for pol in POLICIES:
            for cap in (1, 12, 30):
                ref, ref_res, _ = cc_verify.reference(t, pol, cap)
                central, central_res, m0 = cc_verify.through_manager(t, pol, cap, delay=7)
                direct, direct_res, m1 = cc_verify.through_manager(t, pol, cap, delay=7, flags=GET_SELF_BYPASS)
                self.assertEqual(ref, direct, f"{pol} {cap}: decisions differ from the simulator")
                self.assertEqual(central, direct, f"{pol} {cap}: decisions differ from the centralized path")
                self.assertEqual(ref_res, direct_res)
                self.assertEqual(central_res, direct_res)
                for k in ("accesses", "hits", "admissions", "evictions", "bypasses"):
                    self.assertEqual(m0.stat[k], m1.stat[k], f"{pol} {cap}: {k}")

    def test_exactly_the_bypassed_requests_are_left_to_the_client(self):
        t = trace(jobs=3, objects=120, epochs=3, seed=2)
        for pol in POLICIES:
            _, _, m = cc_verify.through_manager(t, pol, 24, flags=GET_SELF_BYPASS)
            kinds = [r[9] for r in m.log]
            n_bypass = sum(1 for r in m.log if not r[6] and not r[7])       # neither hit nor admitted
            self.assertEqual(m.stat["bypass_redirected"], n_bypass, pol)
            self.assertEqual(len(m.backend.redirected), n_bypass, pol)
            self.assertEqual(kinds.count(KIND_MISS_BYPASS_CLIENT), n_bypass, pol)
            self.assertEqual(m.backend.server_bypass_reads, [], f"{pol}: the server read a bypassed object")
            self.assertEqual(kinds.count(KIND_MISS_BYPASS), 0, pol)
            # without the flag nothing is redirected
            _, _, m = cc_verify.through_manager(t, pol, 24)
            self.assertEqual(m.backend.redirected, [], pol)
            self.assertEqual(len(m.backend.server_bypass_reads), n_bypass, pol)

    def test_clients_with_and_without_the_flag_at_one_server(self):
        t = trace(jobs=4, objects=80, epochs=3, seed=9)
        by_job = lambda job: GET_SELF_BYPASS if job % 2 else 0
        for pol in ("static", "known:epoch"):
            ref, ref_res, _ = cc_verify.reference(t, pol, 16)
            got, got_res, m = cc_verify.through_manager(t, pol, 16, delay=3, flags=by_job)
            self.assertEqual(ref, got, pol)
            self.assertEqual(ref_res, got_res, pol)
            for r in m.log:                         # r: time, job, epoch, pos, obj, size, hit, admitted, evictions, kind
                if not r[6] and not r[7]:
                    self.assertEqual(r[9], KIND_MISS_BYPASS_CLIENT if r[1] % 2 else KIND_MISS_BYPASS)
            self.assertTrue(m.backend.redirected and m.backend.server_bypass_reads)

    def test_hits_and_admissions_stay_at_the_server(self):
        b = Slots.Backend()
        m = CacheManager("static", 2, 4, [(f"f{i}", 10 + i) for i in range(6)], b)
        m.register(1, 0, 6, 12)
        m.announce(1, 0, 0, 6, [0, 1, 2, 0, 3, 1])
        for pos, obj in enumerate([0, 1, 2, 0, 3, 1]):
            m.get(100 + pos, 1, 0, pos, obj, GET_SELF_BYPASS)
            if b.calls[-1][0] == "miss" and b.calls[-1][2] >= 0:
                m.admitted(obj, b.calls[-1][2], True)
        # static with two slots: 0 and 1 are admitted (read by the server, with a slot), 2 and 3 are bypassed
        # (left to the client, with their sizes), the second requests of 0 and 1 are hits from the store
        self.assertEqual([c[0] for c in b.calls], ["miss", "miss", "redirect", "hit", "redirect", "hit"])
        self.assertTrue(all(c[2] >= 0 for c in b.calls if c[0] == "miss"))
        self.assertEqual([c[2] for c in b.calls if c[0] == "redirect"], [12, 13])
        m.check()


class ClientAdmission(unittest.TestCase):
    """A client may also read an object the cache stores, and send it. Again only who reads changes."""

    BOTH = GET_SELF_BYPASS | GET_SELF_ADMIT

    def test_decisions_are_those_of_the_centralized_path_and_of_the_simulator(self):
        t = trace(jobs=4, objects=90, overlap=0.5, rates=[1, 2, 4, 1], seed=7)
        for pol in POLICIES:
            for cap in (1, 12, 30):
                ref, ref_res, _ = cc_verify.reference(t, pol, cap)
                central, central_res, m0 = cc_verify.through_manager(t, pol, cap, delay=7)
                for flags in (self.BOTH, GET_SELF_ADMIT):
                    got, got_res, m1 = cc_verify.through_manager(t, pol, cap, delay=7, flags=flags)
                    self.assertEqual(ref, got, f"{pol} {cap} {flags}: decisions differ from the simulator")
                    self.assertEqual(central, got, f"{pol} {cap} {flags}: decisions differ from the centralized path")
                    self.assertEqual(ref_res, got_res)
                    for k in ("accesses", "hits", "admissions", "evictions", "bypasses"):
                        self.assertEqual(m0.stat[k], m1.stat[k], f"{pol} {cap} {flags}: {k}")
                    self.assertEqual(m1.stat["puts_refused"] + m1.stat["puts_timed_out"] + m1.stat["admission_failures"], 0)

    def test_with_both_flags_the_server_reads_no_file(self):
        t = trace(jobs=3, objects=120, epochs=3, seed=2)
        for pol in POLICIES:
            _, _, m = cc_verify.through_manager(t, pol, 24, delay=5, flags=self.BOTH)
            kinds = [r[9] for r in m.log]
            n_admit = sum(1 for r in m.log if r[7])
            self.assertGreater(n_admit, 0, pol)
            self.assertEqual(len(m.backend.client_admits), n_admit, pol)
            self.assertEqual(m.stat["admissions_by_client"], n_admit, pol)
            self.assertEqual(m.stat["puts"], n_admit, f"{pol}: every admission left to a client ends with its PUT")
            self.assertEqual(kinds.count(KIND_MISS_ADMIT_CLIENT), n_admit, pol)
            self.assertEqual(kinds.count(KIND_MISS_ADMIT) + kinds.count(KIND_MISS_BYPASS), 0, pol)
            self.assertEqual(m.backend.server_admit_reads + m.backend.server_bypass_reads, [], f"{pol}: the server read a file")
            # the admit flag alone: admitted objects by the client, bypassed ones by the server
            _, _, m = cc_verify.through_manager(t, pol, 24, delay=5, flags=GET_SELF_ADMIT)
            self.assertEqual(len(m.backend.client_admits), n_admit, pol)
            self.assertEqual(m.backend.server_admit_reads, [], pol)
            self.assertEqual(m.backend.redirected, [], pol)

    def test_clients_of_all_kinds_at_one_server(self):
        t = trace(jobs=6, objects=80, epochs=3, seed=9)
        by_job = lambda job: (0, GET_SELF_BYPASS, self.BOTH)[job % 3]
        for pol in ("lru", "known:epoch"):
            ref, ref_res, _ = cc_verify.reference(t, pol, 16)
            got, got_res, m = cc_verify.through_manager(t, pol, 16, delay=3, flags=by_job)
            self.assertEqual(ref, got, pol)
            self.assertEqual(ref_res, got_res, pol)
            for r in m.log:                         # r: time, job, epoch, pos, obj, size, hit, admitted, evictions, kind
                if r[7]:
                    self.assertEqual(r[9], KIND_MISS_ADMIT_CLIENT if r[1] % 3 == 2 else KIND_MISS_ADMIT)
            self.assertTrue(m.backend.client_admits and m.backend.server_admit_reads)

    def manager(self, policy="lru", capacity=2, spare=2, objects=8, jobs=2, **kw):
        self.b = Slots.Backend()
        self.now = [0.0]
        m = CacheManager(policy, capacity, capacity + spare, [(f"f{i}", 10 + i) for i in range(objects)], self.b,
                         clock=lambda: self.now[0], **kw)
        for j in range(1, jobs + 1):
            m.register(j, 0, objects, objects)
            m.announce(j, 0, 0, objects, list(range(objects)))
        return m

    def test_the_put_completes_the_admission_and_requests_wait_for_it(self):
        m = self.manager()
        m.get(100, 1, 0, 0, 0, self.BOTH)            # miss, admitted: the client is told to read and send
        what, req, slot = self.b.calls[-1]
        self.assertEqual((what, req), ("client_admit", 100))
        self.assertEqual(m.client_puts[slot][0], 0)
        n = len(self.b.calls)
        m.get(200, 2, 0, 0, 0, self.BOTH)            # the same object from another job: waits for the first client's bytes
        self.assertEqual(len(self.b.calls), n)
        self.assertEqual(m.stat["hit_waits"], 1)
        m.check()
        m.put(900, 0, slot)                          # the bytes arrive
        self.assertEqual(self.b.calls[-1], ("store", 900, slot))
        self.assertNotIn(slot, m.client_puts)
        self.assertNotIn(0, m.slot_of, "not in the store before the copy has finished")
        m.admitted(0, slot, True)                    # pulled and copied into the slot
        self.assertEqual(self.b.calls[-1], ("hit", 200, slot, 4))
        self.assertEqual(m.slot_of[0], slot)
        m.hit_done(slot)
        m.check()

    def test_a_put_that_is_not_expected_is_refused(self):
        m = self.manager()
        m.get(100, 1, 0, 0, 0, self.BOTH)
        slot = self.b.calls[-1][2]
        m.put(901, 1, slot)                          # another object for that slot
        self.assertEqual(self.b.calls[-1], ("fail", 901, -116))
        m.put(902, 0, slot + 1 if slot + 1 < m.nslots else slot - 1)   # the object for another slot
        self.assertEqual(self.b.calls[-1], ("fail", 902, -116))
        m.put(903, 0, slot)                          # the expected one
        self.assertEqual(self.b.calls[-1], ("store", 903, slot))
        m.put(904, 0, slot)                          # and once more
        self.assertEqual(self.b.calls[-1], ("fail", 904, -116))
        self.assertEqual(m.stat["puts_refused"], 3)
        self.assertEqual(m.stat["puts"], 1)
        m.admitted(0, slot, True)
        m.check()

    def test_a_client_that_cannot_read_ends_the_admission(self):
        m = self.manager()
        m.get(100, 1, 0, 0, 0, self.BOTH)
        slot = self.b.calls[-1][2]
        m.get(200, 2, 0, 0, 0)                       # waits
        m.put(900, 0, slot, failed=True)
        self.assertIn(("fail", 900, -5), self.b.calls)
        self.assertEqual(self.b.calls[-1], ("miss", 200, -1), "the waiting request is read from storage")
        self.assertIn(slot, m.free)
        self.assertEqual(m.stat["admission_failures"], 1)
        m.check()

    def test_a_client_that_never_sends_loses_the_admission(self):
        m = self.manager(put_timeout=30.0)
        m.get(100, 1, 0, 0, 0, self.BOTH)
        slot = self.b.calls[-1][2]
        m.get(200, 2, 0, 0, 0)                       # waits for the bytes
        self.now[0] = 29.0
        m.tick()
        self.assertIn(slot, m.client_puts, "not given up before the timeout")
        self.now[0] = 31.0
        m.tick()
        self.assertEqual(m.stat["puts_timed_out"], 1)
        self.assertEqual(self.b.calls[-1], ("miss", 200, -1))
        self.assertIn(slot, m.free)
        self.assertFalse(m.client_puts or m.loading or m.waiters)
        m.check()
        m.put(900, 0, slot)                          # the client sends after all: too late
        self.assertEqual(self.b.calls[-1], ("fail", 900, -116))
        m.check()

    def test_evicted_while_the_client_reads(self):
        m = self.manager(capacity=1, spare=3, jobs=1)
        m.get(100, 1, 0, 0, 0, self.BOTH)            # object 0 -> slot a, the client reads
        a = self.b.calls[-1][2]
        m.get(101, 1, 0, 1, 1, self.BOTH)            # capacity 1: object 1 evicts object 0
        b = self.b.calls[-1][2]
        self.assertEqual(m.orphan, {a: 0})
        m.check()
        m.put(900, 0, a)                             # the bytes of object 0 still arrive and are taken
        self.assertEqual(self.b.calls[-1], ("store", 900, a))
        m.admitted(0, a, True)                       # after the copy the slot is simply released
        self.assertIn(a, m.free)
        self.assertNotIn(0, m.slot_of)
        m.put(901, 1, b)
        m.admitted(1, b, True)
        self.assertEqual(m.slot_of, {1: b})
        m.check()


class ArrayRekeying(unittest.TestCase):
    """The manager's known-order policy re-keys its residents with arrays (KnownOrder(dense=...)); the simulator's
    reference does it object by object. With a short refresh interval the pass runs often in both."""

    def setUp(self):
        crossjob.KnownOrder.check_rekey = True          # also compares every array pass with the per-object keys

    def tearDown(self):
        crossjob.KnownOrder.check_rekey = False

    def test_decisions_equal_the_simulator_with_frequent_passes(self):
        acc = trace(jobs=5, objects=150, epochs=3, seed=21, rates=[1, 1, 2, 3, 1])
        for pol in ("known:epoch", "known:epoch2"):
            for delay in (0, 9):
                ref, ref_res, _ = cc_verify.reference(acc, pol, 31, refresh=29)
                got, got_res, mgr = cc_verify.through_manager(acc, pol, 31, delay=delay, refresh=29)
                self.assertTrue(mgr.policy.dense)
                first = next((i for i, (x, y) in enumerate(zip(ref, got)) if x != y), None)
                self.assertIsNone(first, f"{pol}: decisions differ from access {first}")
                self.assertTrue(ref_res == got_res, f"{pol}: resident sets differ")

    def test_with_prefetching_and_a_job_that_leaves_its_order(self):
        acc = trace(jobs=3, objects=120, epochs=3, seed=4)
        swapped = 0
        for i in range(len(acc) - 1):                    # job 1 sometimes reads another file than it announced
            a = acc[i]
            if a.job == 1 and i % 17 == 0:
                acc[i] = Access(a.t, a.job, a.epoch, (a.obj + 7) % 120, 1)
                swapped += 1
        announced = trace(jobs=3, objects=120, epochs=3, seed=4)
        _, _, mgr = through_manager_announcing(announced, acc, "known:epoch2", 30, refresh=31,
                                               prefetch=dict(par=4, lead=6.0, unused=12))
        self.assertEqual(mgr.stat["order_mismatches"], swapped)
        self.assertGreater(mgr.stat["prefetch_issued"], 0)


def through_manager_announcing(announced, accesses, policy, capacity, refresh, prefetch=None):
    """As cc_verify.through_manager, but the jobs announce the orders of `announced` and read `accesses`."""
    orig = cc_verify.runs_of
    calls = [0]

    def runs(_):
        calls[0] += 1
        return orig(announced)
    cc_verify.runs_of = runs
    try:
        return cc_verify.through_manager(accesses, policy, capacity, refresh=refresh, prefetch=prefetch)
    finally:
        cc_verify.runs_of = orig


class Slots(unittest.TestCase):
    class Backend:
        def __init__(self):
            self.calls = []

        def hit(self, req, slot, size, kind):
            self.calls.append(("hit", req, slot, kind))

        def miss(self, req, path, size, slot):
            self.calls.append(("miss", req, slot))

        def redirect(self, req, size, slot):
            self.calls.append(("redirect", req, size) if slot < 0 else ("client_admit", req, slot))

        def store(self, req, slot, size):
            self.calls.append(("store", req, slot))

        def fail(self, req, code):
            self.calls.append(("fail", req, code))

    def manager(self, policy="lru", capacity=2, spare=2, objects=8):
        self.b = self.Backend()
        m = CacheManager(policy, capacity, capacity + spare, [(f"f{i}", 10 + i) for i in range(objects)], self.b)
        m.register(1, 0, objects, objects)
        m.announce(1, 0, 0, objects, list(range(objects)))
        return m

    def test_slot_not_reused_while_read(self):
        m = self.manager(capacity=1, spare=2)
        m.register(2, 0, 8, 8)
        m.announce(2, 0, 0, 8, list(range(8)))
        m.get(100, 1, 0, 0, 0)                       # miss, admitted
        a = self.b.calls[-1][2]
        m.admitted(0, a, True)
        m.get(200, 2, 0, 0, 0)                       # hit: a transfer now reads slot a
        self.assertEqual(self.b.calls[-1], ("hit", 200, a, 1))
        m.get(101, 1, 0, 1, 1)                       # capacity 1: object 1 evicts object 0
        b = self.b.calls[-1][2]
        self.assertNotEqual(a, b, "the slot that is being read was handed out")
        self.assertIn(a, m.draining)
        self.assertNotIn(a, m.free)
        m.check()
        m.hit_done(a)                                # the transfer ends: now the slot is free
        self.assertIn(a, m.free)
        m.admitted(1, b, True)
        m.check()

    def test_request_waits_for_running_admission(self):
        m = self.manager()
        m.register(2, 0, 8, 8)
        m.announce(2, 0, 0, 8, [0, 1, 2, 3, 4, 5, 6, 7])
        m.get(100, 1, 0, 0, 0)                       # miss; copy into the store not finished yet
        slot = self.b.calls[-1][2]
        n = len(self.b.calls)
        m.get(200, 2, 0, 0, 0)                       # same object: a hit for the policy, but the bytes are not there
        self.assertEqual(len(self.b.calls), n, "the second request must wait")
        self.assertEqual(m.stat["hit_waits"], 1)
        m.admitted(0, slot, True)
        self.assertEqual(self.b.calls[-1], ("hit", 200, slot, 4))
        self.assertEqual(m.pins[slot], 1)
        m.hit_done(slot)
        m.check()

    def test_evicted_during_copy_then_admitted_again(self):
        m = self.manager(capacity=1, spare=3)
        m.get(100, 1, 0, 0, 0)                       # object 0 -> slot a, copy running
        a = self.b.calls[-1][2]
        m.get(101, 1, 0, 1, 1)                       # object 1 evicts object 0 while its copy runs
        b = self.b.calls[-1][2]
        self.assertNotEqual(a, b)
        self.assertEqual(m.orphan, {a: 0})
        m.register(2, 0, 1, 1)
        m.announce(2, 0, 0, 1, [0])
        m.get(200, 2, 0, 0, 0)                       # object 0 again: a miss, admitted into a third slot
        c = self.b.calls[-1][2]
        self.assertNotIn(c, (a, b))
        m.admitted(0, a, True)                       # the first copy finishes: its slot is simply released
        self.assertIn(a, m.free)
        self.assertNotIn(0, m.slot_of)
        m.admitted(0, c, True)
        self.assertEqual(m.slot_of.get(0), c)
        m.admitted(1, b, True)
        m.check()

    def test_requests_are_processed_in_announced_order(self):
        m = self.manager(policy="known:epoch", capacity=4, objects=6)
        m.get(3, 1, 0, 2, 2)                         # position 2 arrives first
        m.get(2, 1, 0, 1, 1)
        self.assertEqual(self.b.calls, [], "held until position 0 has arrived")
        m.get(1, 1, 0, 0, 0)
        self.assertEqual([c[1] for c in self.b.calls], [1, 2, 3])
        self.assertEqual(m.stat["order_mismatches"], 0)

    def test_wrong_object_is_counted(self):
        m = self.manager()
        m.get(1, 1, 0, 0, 5)                         # announced object 0 at position 0, asked for 5
        self.assertEqual(m.stat["order_mismatches"], 1)

    def test_unknown_job_is_refused(self):
        m = self.manager()
        m.get(1, 99, 0, 0, 0)
        self.assertEqual(self.b.calls[-1][0], "fail")


class Prefetch(unittest.TestCase):
    """The prefetcher of the manager with a stub data plane: accounting and invariants."""

    def run_pf(self, policy, delay=0, **kw):
        acc = trace(jobs=3, objects=120, epochs=3, seed=4)
        pf = dict(par=4, lead=6.0, unused=12)
        pf.update(kw)
        got, _, mgr = cc_verify.through_manager(acc, policy, 30, delay=delay, prefetch=pf)
        st = mgr.stat
        self.assertEqual(st["prefetch_done"], st["prefetch_issued"])
        self.assertEqual(st["prefetch_issued"], st["prefetch_in_time"] + st["prefetch_late"] + st["prefetch_evicted_unused"] + len(mgr.pf))
        return acc, got, mgr

    def test_prefetched_files_are_hits_and_everything_is_accounted_for(self):
        acc, got, mgr = self.run_pf("known:epoch")
        plain, _, _ = cc_verify.through_manager(acc, "known:epoch", 30)
        self.assertGreater(mgr.stat["prefetch_in_time"], 0)
        self.assertGreater(sum(g[0] for g in got), sum(g[0] for g in plain))      # more requests find their file

    def test_delayed_reads_make_late_prefetches_not_errors(self):
        _, _, mgr = self.run_pf("known:epoch", delay=6)
        self.assertGreater(mgr.stat["prefetch_late"] + mgr.stat["prefetch_in_time"], 0)

    def test_limits_hold(self):
        acc = trace(jobs=3, objects=120, epochs=2, seed=5)
        seen = []

        class Probe(cc_verify.Stub):
            def prefetch(self, obj, path, size, slot):
                seen.append((self.mgr.pf_inflight, len(self.mgr.pf)))
                super().prefetch(obj, path, size, slot)
        orig = cc_verify.Stub
        cc_verify.Stub = Probe
        try:
            cc_verify.through_manager(acc, "known:epoch", 30, delay=5, prefetch=dict(par=2, lead=8.0, unused=5))
        finally:
            cc_verify.Stub = orig
        self.assertTrue(seen)
        self.assertLessEqual(max(a for a, _ in seen), 2)
        self.assertLessEqual(max(b for _, b in seen), 5)

    def test_window_follows_the_rate_after_a_burst_at_the_start(self):
        # A job with several read streams sends its first requests at once. The rate measured then is far too
        # high; the window must shrink to `lead` seconds of the job's real rate, not stay at what it was then.
        order = list(range(400))
        times = [1e-6 * i for i in range(8)] + [0.1 * i for i in range(1, 393)]       # 8 at once, then 10 per second
        acc = [cc_verify.Access(float(f"{t:.6f}"), 0, 0, o, 1) for t, o in zip(times, order)]
        seen = []

        class Probe(cc_verify.Stub):
            def prefetch(self, obj, path, size, slot):
                seen.append((self.mgr.clock(), len(self.mgr.pf)))
                super().prefetch(obj, path, size, slot)
        orig = cc_verify.Stub
        cc_verify.Stub = Probe
        try:
            _, _, mgr = cc_verify.through_manager(acc, "known:epoch", 300, prefetch=dict(par=4, lead=2.0, unused=200))
        finally:
            cc_verify.Stub = orig
        late = [n for t, n in seen if t > 10.0]
        self.assertTrue(late)
        self.assertLessEqual(max(late), 40)            # 2 s at 10 files per second is 20; the estimate is still a little high
        self.assertEqual(mgr.stat["prefetch_evicted_unused"], 0)

    def test_two_epoch_lookahead_removes_the_cut_at_the_epoch_end(self):
        _, _, one = self.run_pf("known:epoch")
        _, _, two = self.run_pf("known:epoch2")
        self.assertGreater(one.stat["prefetch_window_cut"], 0)
        self.assertLess(two.stat["prefetch_window_cut"], one.stat["prefetch_window_cut"])

    def test_no_prefetching_without_a_known_order_policy(self):
        acc = trace(jobs=2, objects=60, epochs=2, seed=6)
        _, _, mgr = cc_verify.through_manager(acc, "lru", 15, prefetch=dict(par=4, lead=6.0, unused=8))
        self.assertEqual(mgr.stat["prefetch_issued"], 0)


class Lookahead(unittest.TestCase):
    def test_two_epochs_are_visible_when_announced(self):
        look = OnlineLookahead("epoch2")
        look.add_job(0, 9)
        look.add_epoch(0, 0, [5, 6, 7])
        self.assertEqual(look.reveal(0, 0), [(1, 6), (2, 7)])           # the next epoch is not announced yet
        look.add_epoch(0, 1, [7, 5, 6])
        self.assertEqual(look.reveal(0, 1), [(3, 7), (4, 5), (5, 6)])   # now visible to the end of the next epoch
        self.assertFalse(look.complete(0))
        look.add_epoch(0, 2, [6, 7, 5])
        self.assertEqual(look.reveal(0, 3), [(6, 6), (7, 7), (8, 5)])
        self.assertTrue(look.complete(0))
        self.assertEqual(look.ahead(0, 3, 2), [(4, 5), (5, 6)])

    def test_reveals_the_rest_of_the_epoch(self):
        look = OnlineLookahead()
        look.add_job(7, 6)
        look.add_epoch(7, 0, [10, 11, 12])
        self.assertEqual(look.reveal(7, 0), [(1, 11), (2, 12)])
        self.assertEqual(look.reveal(7, 1), [])
        look.add_epoch(7, 1, [12, 10, 11])
        self.assertEqual(look.reveal(7, 3), [(4, 10), (5, 11)])
        self.assertFalse(look.is_last(7, 4))
        self.assertTrue(look.is_last(7, 5))


if __name__ == "__main__":
    unittest.main()
