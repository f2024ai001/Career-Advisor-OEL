"""Rule-based advisory agent: normalise -> match -> score -> decide -> explain."""
import difflib
import json
import re
from pathlib import Path

KB_PATH = Path(__file__).with_name("knowledge_base.json")
NEGATORS = {"not", "no", "never", "hate", "dislike", "don't", "dont", "without"}
CLOSE_MARGIN = 0.15   # top two within 15% of each other = "close call"
MIN_SCORE = 4         # below this there is not enough evidence to decide


class AdvisoryAgent:
    def __init__(self, kb_path=KB_PATH):
        kb = json.loads(Path(kb_path).read_text(encoding="utf-8"))
        self.domains = kb["domains"]
        self.aliases = kb["aliases"]
        self.field_weights = kb["field_weights"]

        # Inverted index: term -> [(domain, weight)]. Built once, looked up in O(1).
        self.index = {}
        for domain, info in self.domains.items():
            for term, weight in info["signals"].items():
                self.index.setdefault(term, []).append((domain, weight))

        self.words = {w for term in self.index for w in term.split()}
        self.max_len = max(len(term.split()) for term in self.index)

    # ---- Step 1: normalise ----
    def _tokens(self, clause):
        """Lower-case, expand aliases, repair small typos."""
        out = []
        for tok in re.findall(r"[a-z][a-z+#']*", clause.lower()):
            if tok in self.aliases:
                out += self.aliases[tok].split()
            elif tok in self.words or tok in NEGATORS or len(tok) < 5:
                out.append(tok)
            else:
                near = difflib.get_close_matches(tok, self.words, n=1, cutoff=0.84)
                out.append(near[0] if near else tok)
        return out

    # ---- Step 2: match ----
    def extract_terms(self, text):
        """Return known terms in text, ignoring anything after a negator."""
        found = set()
        for clause in re.split(r"[,;.\n/&]|\bbut\b|\band\b", text.lower()):
            tokens = self._tokens(clause)
            for i, tok in enumerate(tokens):
                if tok in NEGATORS:
                    tokens = tokens[:i]
                    break
            i = 0
            while i < len(tokens):
                # longest phrase first, so "graphic design" beats "design"
                for n in range(min(self.max_len, len(tokens) - i), 0, -1):
                    phrase = " ".join(tokens[i:i + n])
                    if phrase in self.index:
                        found.add(phrase)
                        i += n
                        break
                else:
                    i += 1
        return found

    # ---- Steps 3-5: score, decide, explain ----
    def advise(self, level, skills="", subjects="", interests=""):
        # A term counts once, using the strongest field it appeared in.
        best_field = {}
        for field, text in (("skills", skills), ("interests", interests),
                            ("subjects", subjects)):
            for term in self.extract_terms(text):
                best_field.setdefault(term, field)

        scores = {d: 0 for d in self.domains}
        evidence = {d: [] for d in self.domains}
        for term, field in best_field.items():
            for domain, weight in self.index[term]:
                points = weight * self.field_weights[field]
                scores[domain] += points
                evidence[domain].append((term, field, points))

        ranking = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
        (top, top_score), (second, second_score) = ranking[0], ranking[1]

        if top_score < MIN_SCORE:
            return {"status": "insufficient", "domain": None, "ranking": ranking,
                    "evidence": [], "courses": [], "project": "", "share": 0,
                    "note": "Not enough evidence. Add more specific skills or interests."}

        close = (top_score - second_score) / top_score <= CLOSE_MARGIN
        tie = top_score == second_score
        note = (f"Tie with {second} ({top_score} points each). Listed alphabetically: "
                "add more detail to separate them." if tie else
                f"Close call with {second} ({second_score} vs {top_score} points)."
                if close else
                f"Clear lead of {top_score - second_score} points over {second}.")
        return {
            "status": "close" if close else "ok",
            "domain": top,
            "ranking": ranking,
            "share": round(100 * top_score / sum(scores.values())),
            "evidence": sorted(evidence[top], key=lambda e: (-e[2], e[0])),
            "courses": self.domains[top]["roadmap"][level],
            "project": self.domains[top]["project"],
            "note": note,
        }
