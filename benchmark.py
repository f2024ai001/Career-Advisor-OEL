"""Accuracy and speed of the lookup logic. Run:  python benchmark.py"""
import random
import re
import string
import timeit

from engine import AdvisoryAgent

DS, ML, SE = "Data Scientist", "ML / AI Engineer", "Software Engineer"
UX, SEC, OPS = "UI/UX Designer", "Cybersecurity Analyst", "Cloud / DevOps Engineer"

# (group, expected, skills, subjects, interests)
CASES = [
    ("plain", DS, "pandas, sql", "statistics", "data analysis"),
    ("plain", ML, "pytorch, python", "linear algebra", "computer vision"),
    ("plain", SE, "java, git", "data structures", "backend"),
    ("plain", UX, "figma", "psychology", "prototyping"),
    ("plain", SEC, "linux", "computer networks", "ethical hacking"),
    ("plain", OPS, "docker, aws", "operating systems", "automation"),
    ("typo", DS, "panda, sql", "statistcs", "visualisation"),
    ("typo", ML, "tensorflow", "mathematics", "deep learnig"),
    ("typo", UX, "figma", "", "wireframng, desgin"),
    ("typo", SEC, "", "cryptograhpy", "cyber security"),
    ("negation", SE, "java", "algorithms", "I do not like design"),
    ("negation", DS, "sql, pandas", "statistics", "no web development"),
    ("negation", UX, "figma", "", "I hate programming, love creativity"),
    ("typo-only", DS, "pandsa", "statistcs", ""),
    ("typo-only", UX, "", "", "wireframng, protoyping"),
    ("typo-only", OPS, "kubernets, dockr", "", ""),
    ("neg-only", OPS, "docker", "", "I do not like design or figma or drawing"),
    ("neg-only", SE, "java", "", "never design, no figma, not drawing"),
    ("phrasing", SE, "I build websites", "", "making apps"),
    ("phrasing", UX, "", "art", "making screens look nice"),
    ("phrasing", SEC, "", "", "protecting systems from hackers"),
]


def baseline(agent, skills, subjects, interests):
    """Naive method: unweighted substring count."""
    text = f"{skills} {subjects} {interests}".lower()
    scores = {d: sum(t in text for t in info["signals"])
              for d, info in agent.domains.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] else None


def accuracy():
    agent = AdvisoryAgent()
    print("group       n  baseline  agent")
    for group in ("plain", "typo", "negation", "typo-only", "neg-only", "phrasing"):
        rows = [c for c in CASES if c[0] == group]
        base = sum(baseline(agent, *c[2:]) == c[1] for c in rows)
        ours = 0
        for _, expected, s, sub, i in rows:
            got = agent.advise("Beginner", s, sub, i)["domain"]
            ours += got == expected
            if got != expected:
                print(f"   miss: expected {expected}, got {got}  <- {s!r} {sub!r} {i!r}")
        print(f"{group:<10} {len(rows):>2}  {base:>8}  {ours:>5}")


def speed():
    rng = random.Random(1)
    query = "python pandas sql statistics machine learning figma docker " * 3
    words = query.split()
    print("\nterms   linear scan (us)   hash index (us)")
    for size in (100, 1000, 10000):
        vocab = {"".join(rng.choices(string.ascii_lowercase, k=8)) for _ in range(size)}
        vocab |= set(words)
        patterns = [re.compile(rf"\b{re.escape(t)}\b") for t in vocab]
        scan = min(timeit.repeat(lambda: [p for p in patterns if p.search(query)],
                                 number=20, repeat=5)) / 20
        hashed = min(timeit.repeat(lambda: [w for w in words if w in vocab],
                                   number=2000, repeat=5)) / 2000
        print(f"{size:>5}   {scan * 1e6:>16.1f}   {hashed * 1e6:>15.2f}")

    agent = AdvisoryAgent()
    for label, text in (("correct spelling", "statistics, figma, docker"),
                        ("with typos", "statistcs, wireframng, kubernets")):
        t = min(timeit.repeat(lambda: agent.advise("Beginner", text),
                              number=200, repeat=5)) / 200
        print(f"full advice, {label}: {t * 1000:.2f} ms")


if __name__ == "__main__":
    accuracy()
    speed()
