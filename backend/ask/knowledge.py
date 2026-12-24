"""What the agent knows: site.json (facts, written by hand) and pages.json (contact and page text, built by tools/build_agent_files.py)."""
import json
import os
import re
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, fallback):
    try:
        with open(os.path.join(HERE, name), encoding="utf-8") as fh:
            return json.load(fh)
    except OSError:
        return fallback


SITE = _load("site.json", {})
_BUILT = _load("pages.json", {"contact": "", "pages": []})
CONTACT, PAGES = _BUILT["contact"], _BUILT["pages"]
STOP = set("a an and are about can do does for from has have he his how i in is it me my of on or that the their "
           "they this to was what when where which who with you your diego "
           "como con cual de del el en es esta ha la las lo los para por que se su sus un una y".split())


def profile():
    return {"contact": CONTACT, **{k: v for k, v in SITE.items() if k not in ("projects", "pages")}}


def facts_text():
    s = SITE
    out = [s["name"] + ". " + s["headline"], s["summary"]]
    for job in s["experience"]:
        out.append(f"{job['company']}: {job['role']}, {job['period']}. " + " ".join(job["highlights"]))
    out += s["education"]
    out += [f"Skills, {k}: {v}" for k, v in s["skills"].items()]
    out += ["Open source: " + x for x in s["open_source"]]
    out += [f"Project {p['name']} ({p['status']}) {p['url']}: {p['summary']}" for p in s["projects"]]
    out += [f"Post \"{p['title']}\" {p['url']}: {p['excerpt']}" for p in PAGES if p.get("kind") == "post"]
    out += ["Away from the desk: " + s["away_from_desk"], "Open questions: " + " ".join(s["open_questions"])]
    return "\n".join(out)


def _words(text):
    text = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    return [w for w in re.findall(r"[a-z0-9]{2,}", text) if w not in STOP]


def _chunks(text, size=900):
    chunk = ""
    for para in text.split("\n"):
        if chunk and len(chunk) + len(para) > size:
            yield chunk
            chunk = ""
        chunk += ("\n" if chunk else "") + para[:3000]
    if chunk:
        yield chunk


_PASSAGES = [(p, c, set(_words(p["title"] + " " + c))) for p in PAGES for c in _chunks(p["text"])]


def search(query, limit=5):
    """Plain keyword search over page passages; rare words count more, two passages per page at most."""
    words = set(_words(query))
    seen = {w: sum(w in have for _, _, have in _PASSAGES) for w in words}
    scored = [(sum((1 + seen[w]) ** -0.5 for w in words & have), page, chunk) for page, chunk, have in _PASSAGES]
    out, used = [], {}
    for score, page, chunk in sorted(scored, key=lambda x: -x[0]):
        if not score or len(out) == limit:
            break
        if used.get(page["url"], 0) < 2:
            used[page["url"]] = used.get(page["url"], 0) + 1
            out.append({"title": page["title"], "url": page["url"], "text": chunk})
    return out


def page(path):
    path = re.sub(r"^https?://[^/]+", "", path.strip()) or "/"
    want = path.split("#")[0].split("?")[0].removesuffix("index.html").rstrip("/") or "/"
    return next((p for p in PAGES if (p["path"].rstrip("/") or "/") == want), None)
