#!/usr/bin/env python3
"""Report 0170: a small timeline model of 1+2's prompt reading (a calculation, not a measurement), from the calls in
src/program/generate.cpp (MixedSplitHost::prefill, FrontDrafter::prefill, f_mtp_prefill) and src/prefill/prefill.cpp:
- the front stage (4070) reads chunk c+1 ahead when the first R9700 takes chunk c, except after a chunk that ends at a checkpoint;
- a stage starts its next chunk once the next stage has finished the one before, the drafter's rows (MtpPrefill) included;
- MtpPrefill waits for the chunk the 4070 has in flight; where it meets a PfWait on the link, the next PfStart goes first.
Import: sim(F, G0, G1, ...) with the stages' ms per chunk."""


def sim(F, G0, G1, copy=23, draft=45, snap=20, ck=lambda c: c % 2 == 1, waits=True):
    """-> ms: end, the first R9700's wait for rows, MtpPrefill calls in all, the 4070 without a chunk."""
    n = len(F)
    fs, fe = [None] * n, [None] * n
    t = last = wait0 = calls = 0
    req = None                                            # when the drafter's rows of the last stage's chunk arrive

    def start(c, at):
        nonlocal last
        fs[c] = max(at, last)
        last = fe[c] = fs[c] + F[c]

    def mtp(r):
        nonlocal calls
        s = r
        for c in range(n):
            if waits and fs[c] is not None and r < fe[c]:
                s = max(s, fe[c])
        calls += s + draft - r
        return s + draft
    start(0, 0)
    for c in range(n):
        if fs[c] is None:
            start(c, t)
        a = max(t, fe[c])
        wait0 += a - t
        if c + 1 < n and not ck(c):
            start(c + 1, a)
        e = a + G0[c] + (snap if ck(c) else 0)
        j = max(e, mtp(req)) if req is not None else e
        req = j + G1[c] + copy
        t = j
    end = mtp(req)
    return end, wait0, calls, end - sum(F)


if __name__ == '__main__':
    for F, G0, G1, m in (([889, 889, 901, 854], [818] * 3 + [750], [764, 797, 828, 755], 6255),
                         ([889, 887, 899, 909, 915, 925, 930, 799], [820] * 7 + [680], [765, 797, 829, 813, 786, 792, 800, 680], 11545)):
        print('measured', m, 'model', [round(x) for x in sim(F, G0, G1)], 'read ahead always', [round(x) for x in sim(F, G0, G1, ck=lambda c: False)],
              'drafter does not wait', [round(x) for x in sim(F, G0, G1, waits=False)], 'both', [round(x) for x in sim(F, G0, G1, ck=lambda c: False, waits=False)])
