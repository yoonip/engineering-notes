"""Exhaustive two-core, single-line MSI teaching model with negative controls."""
from collections import Counter, deque
from dataclasses import dataclass, replace
import sys


@dataclass(frozen=True)
class State:
    perm: str = "II"           # actual usable permissions at cores 0 and 1
    data: tuple = (0, 0)
    owner: int = -1            # directory summary, -1 when no M exists
    sharers: int = 0           # two-bit mask, S copies only
    memory: int = 0
    latest: int = 0            # independent observer; never read by protocol
    phase: str = "idle"
    requester: int = -1
    value: int = 0             # queued whole-line store


def patch(pair, i, v):
    return (v, pair[1]) if i == 0 else (pair[0], v)


def grant(s, i, v):
    # Normal calls have no remaining peer permission. Preserve actual peer
    # state even in the early-grant mutant; the directory cannot erase a copy.
    p = s.perm[:i] + "M" + s.perm[i+1:]
    return replace(s, perm=p, data=patch(s.data, i, v), owner=i, sharers=0,
                   phase="idle", requester=-1, value=0, latest=v)


def successors(s, mode):
    if s.phase != "idle":
        i, v = s.requester, s.value
        peer = 1-i
        if s.phase == "inv":
            if mode == "early":
                yield f"BAD grant C{i}={v} before InvAck", grant(s, i, v)
            # Peer loses access before the directory can observe its Ack.
            p = s.perm[:peer] + "I" + s.perm[peer+1:]
            mem = s.data[peer] if s.perm[peer] == "M" else s.memory
            yield f"Inv arrives at C{peer}", replace(s, perm=p,
                data=patch(s.data, peer, 0), memory=mem, phase="ack")
        elif s.phase == "ack":
            if mode == "drop":
                yield "lose InvAck", replace(s, phase="lost")
            yield f"directory receives Ack C{peer}", replace(s,
                owner=-1, sharers=s.sharers & ~(1 << peer), phase="grant")
        elif s.phase == "grant":
            yield f"grant C{i}={v}", grant(s, i, v)
        return

    for i in (0, 1):
        j = 1-i
        here = s.perm[i]
        if here == "I":
            if s.owner == j:
                # Atomic dirty downgrade and data transfer on a read miss.
                data = s.memory if mode == "stale" else s.data[j]
                yield f"GetS C{i} receives {data} from M path", replace(
                    s, perm="SS", owner=-1, sharers=3, memory=s.data[j],
                    data=patch(s.data, i, data))
            else:
                p = s.perm[:i] + "S" + s.perm[i+1:]
                yield f"GetS C{i} receives {s.memory}", replace(s, perm=p,
                    data=patch(s.data, i, s.memory), sharers=s.sharers | (1 << i))
        else:
            # Local loads leave state unchanged. The invariant checks all of
            # their possible return values, even during transient states.
            mem = s.data[i] if here == "M" else s.memory
            p = s.perm[:i] + "I" + s.perm[i+1:]
            yield f"evict C{i}", replace(s, perm=p, data=patch(s.data, i, 0),
                memory=mem, owner=-1, sharers=s.sharers & ~(1 << i))

        for v in (0, 1):
            if s.owner == j or s.sharers & (1 << j):
                yield f"GetM C{i}={v}, send Inv to C{j}", replace(
                    s, requester=i, value=v, phase="inv")
            else:
                yield f"write C{i}={v}", grant(s, i, v)


def violation(s, edges):
    if "M" in s.perm and s.perm not in ("MI", "IM"):
        return "SWMR"
    if any(p != "I" and s.data[i] != s.latest for i,p in enumerate(s.perm)):
        return "STALE_COPY"
    if "M" not in s.perm and s.memory != s.latest:
        return "STALE_MEMORY"
    if s.phase in ("idle", "grant", "inv"):
        expected = s.perm.find("M")
        readers = sum(1 << i for i,p in enumerate(s.perm) if p == "S")
        if (s.owner, s.sharers) != (expected, readers):
            return "DIRECTORY"
    elif s.phase in ("ack", "lost"):
        peer = 1-s.requester
        if s.perm[peer] != "I" or not (s.owner == peer or s.sharers & (1 << peer)):
            return "ACK_STATE"
    if not edges:
        return "STUCK"


def explore(mode):
    start = State()
    parent = {start: None}
    queue = deque([start])
    phases = Counter()
    arcs = 0
    while queue:
        s = queue.popleft()
        phases[s.phase] += 1
        edges = list(successors(s, mode))
        problem = violation(s, edges)
        if problem:
            path = []
            while parent[s] is not None:
                prev, action = parent[s]
                path.append((action, s))
                s = prev
            print(f"COUNTEREXAMPLE mode={mode} reason={problem} steps={len(path)}")
            for action, after in reversed(path):
                print(f"  {action} -> {after}")
            return problem
        arcs += len(edges)
        for action, nxt in edges:
            if nxt not in parent:
                parent[nxt] = (s, action)
                queue.append(nxt)
    print(f"EXHAUSTED states={len(parent)} edges={arcs} phases={dict(phases)}")
    if set(phases) != {"idle", "inv", "ack", "grant"}:
        raise RuntimeError("missing phase")
    return None


if __name__ == "__main__":
    expected = {"clean": None, "early": "SWMR", "drop": "STUCK", "stale": "STALE_COPY"}
    if len(sys.argv) > 1:
        if len(sys.argv) != 2 or sys.argv[1] not in expected:
            raise SystemExit("usage: directory.py [clean|early|drop|stale]")
        raise SystemExit(int(explore(sys.argv[1]) is not None))
    for test, reason in expected.items():
        if explore(test) != reason:
            raise SystemExit("FAIL " + test)
    print("PASS COHERENCE clean=1 rejected=3")
