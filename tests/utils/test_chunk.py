import random
import unittest

import tests  # noqa: F401  (thêm src/code vào sys.path)
from utils.chunk import (
    JOIN_SEP, SEP, getParas, makeText, packBlocks, planSess, splitBlocks,
)


def oldPack(paras, limit):
    """Thuật toán packParas của code cũ (main/readbook/pipeline.py)."""
    blocks, cur, cur_len, over = [], [], 0, 0
    for p in paras:
        if len(p) > limit:
            over += 1
        extra = len(p) if not cur else 2 + len(p)
        if cur and cur_len + extra > limit:
            blocks.append("\n\n".join(cur))
            cur, cur_len = [p], len(p)
        else:
            cur.append(p)
            cur_len += extra
    if cur:
        blocks.append("\n\n".join(cur))
    return blocks, over


def oldPlan(blocks, limit):
    """planSess trước khi tối ưu: khối quá dài đứng riêng một phiên."""
    sessions, cur, cur_len = [], [], 0
    for b in blocks:
        if len(b) > limit:
            if cur:
                sessions.append(JOIN_SEP.join(cur))
                cur, cur_len = [], 0
            sessions.append(b)
            continue
        extra = len(b) if not cur else len(JOIN_SEP) + len(b)
        if cur and cur_len + extra > limit:
            sessions.append(JOIN_SEP.join(cur))
            cur, cur_len = [b], len(b)
        else:
            cur.append(b)
            cur_len += extra
    if cur:
        sessions.append(JOIN_SEP.join(cur))
    return sessions


class PackTest(unittest.TestCase):
    def testSameAsOld(self):
        rnd = random.Random(7)
        for _ in range(300):
            paras = ["x" * rnd.randint(1, 60) for _ in range(rnd.randint(0, 30))]
            limit = rnd.randint(5, 120)
            self.assertEqual(packBlocks(paras, limit), oldPack(paras, limit))

    def testHeadCarry(self):
        blocks = ["a" * 10, "# Head", "b" * 10]
        chunks, _ = packBlocks(blocks, 20, carry=True)
        self.assertEqual(chunks, ["a" * 10, "# Head\n\n" + "b" * 10])
        chunks, _ = packBlocks(blocks, 20, carry=False)
        self.assertEqual(chunks, ["a" * 10 + "\n\n# Head", "b" * 10])

    def testOversize(self):
        chunks, over = packBlocks(["a" * 50, "b"], 10)
        self.assertEqual((chunks, over), (["a" * 50, "b"], 1))


class SessTest(unittest.TestCase):
    def text(self, *sizes):
        return makeText(["x" * n for n in sizes])

    def testSameAsOld(self):
        rnd = random.Random(11)
        for _ in range(300):
            blocks = ["y" * rnd.randint(1, 80) for _ in range(rnd.randint(1, 20))]
            limit = rnd.randint(10, 150)
            self.assertEqual(planSess(makeText(blocks), limit), oldPlan(blocks, limit))

    def testFitsOne(self):
        sessions = planSess(self.text(10, 10), 10 + 10 + len(JOIN_SEP))
        self.assertEqual(len(sessions), 1)

    def testSplitOver(self):
        self.assertEqual([len(s) for s in planSess(self.text(10, 10), 25)], [10, 10])

    def testBigAlone(self):
        self.assertEqual([len(s) for s in planSess(self.text(5, 50, 5), 20)], [5, 50, 5])


class TextTest(unittest.TestCase):
    def testRoundTrip(self):
        chunks = ["a\n\nb", "c"]
        self.assertEqual(splitBlocks(makeText(chunks)), chunks)
        self.assertEqual(makeText([]), "")

    def testParas(self):
        text = f"a\nb\n\n \n c\n{SEP}\nd"
        self.assertEqual(getParas(text), ["a\nb", "c", "d"])


if __name__ == "__main__":
    unittest.main()
