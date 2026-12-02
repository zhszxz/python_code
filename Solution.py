class Solution:
    def findAnagrams(self, s: str, p: str) -> list[int]:
        m, n = len(s), len(p)
        if m < n:
            return []
        p_count = [0] * 26
        diff = 0
        for i in p:
            if p_count[ord(i) - ord("a")] == 0:
                diff += 1
            p_count[ord(i) - ord("a")] += 1

        for i in range(n):
            if p_count[ord(s[i]) - ord("a")] == 1:
                diff -= 1
            p_count[ord(s[i]) - ord("a")] -= 1

        l, r = 0, n - 1
        res = []
        while r < m:
            if diff == 0:
                res.append(l)
            if r >= m - 1:
                break
            r += 1
            if p_count[ord(s[r]) - ord("a")] == 1:
                diff -= 1
            p_count[ord(s[r]) - ord("a")] -= 1

            if p_count[ord(s[l]) - ord("a")] == 0:
                diff += 1
            p_count[ord(s[l]) - ord("a")] += 1
            l += 1

        return res
