"""Shared helpers: private fingerprints of videos and detection of source references (copyright rule).

A generated skill must hold no reference to its source video (no url, id, channel, title or author). Dedup uses a
one-way hash of the video id, which is not a reference.
"""
import hashlib
import re

ID_RE = r"[\w-]{11}"
URL_RES = [r"[?&]v=(" + ID_RE + ")", r"youtu\.be/(" + ID_RE + ")",
           r"/(?:shorts|live|embed|v)/(" + ID_RE + ")"]
# a youtube url that points at a video (11-char id) or a channel; a placeholder like watch?v=<id> does not match
URL_TOKEN = (r"<?https?://(?:www\.|m\.|music\.)?(?:youtube\.com/(?:watch\?(?:[^\s\"'<>]*?&)?v=|shorts/|live/|embed/|v/)"
             r"|youtu\.be/)[\w-]{11}[^\s\"'<>)\]]*>?")
URL_FIND = re.compile(r"(?:youtube\.com/(?:watch\?(?:[^\s\"'<>]*?&)?v=|shorts/|live/|embed/|v/|@|channel/|c/|user/)"
                      r"|youtu\.be/)(?:[\w-]{11}|[\w@.%-]{2,})", re.I)
VIDEO_URL_FIND = re.compile(r"(?:youtube\.com/(?:watch\?(?:[^\s\"'<>]*?&)?v=|shorts/|live/|embed/|v/)|youtu\.be/)"
                            r"(" + ID_RE + ")")
SOURCE_HEADING = re.compile(r"^(#{1,6})\s*(?:sources?|source\s+videos?|v[ií]deos?\s+de\s+origem)\s*:?\s*$",
                            re.I | re.M)
PROV_RE = re.compile(r"v[ií]deos?\s+(?:belongs?\s+to\s+(?:its|their|the)\s+authors?"
                     r"|pertence(?:m)?\s+(?:ao|aos|à|às)\s+(?:seus?|suas?)\s+autor(?:es|as?)?)", re.I)
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def extract_id(arg):
    arg = arg.strip()
    for rx in URL_RES:
        m = re.search(rx, arg)
        if m:
            return m.group(1)
    # a bare token is an id only if it is not a plain lowercase word (so keywords are not taken for ids)
    return arg if re.fullmatch(ID_RE, arg) and not arg.islower() else None


def fingerprint(video_id):
    return hashlib.sha256(("yt:" + video_id).encode("utf-8")).hexdigest()


def ids_in(text):
    return sorted(set(VIDEO_URL_FIND.findall(text)))


def words(text):
    return re.findall(r"\w+", text.lower())


def term_hash(term):
    return hashlib.sha256(" ".join(words(term)).encode("utf-8")).hexdigest()


def ngram_hashes(text, max_n=6):
    ws = words(text)
    return {hashlib.sha256(" ".join(ws[i:i + n]).encode("utf-8")).hexdigest()
            for n in range(1, max_n + 1) for i in range(len(ws) - n + 1)}


def title_hashes(title, min_n=3, max_n=6):
    """Hashes of every min_n to max_n word window of a (long) title, normalised like term_hash."""
    ws = words(title)
    return {hashlib.sha256(" ".join(ws[i:i + n]).encode("utf-8")).hexdigest()
            for n in range(min_n, max_n + 1) for i in range(len(ws) - n + 1)}


def utf8_stdout():
    """Force UTF-8 output (Windows consoles default to a legacy code page) where the stream allows it."""
    import sys
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
