"""Checks in plain code around the model: what goes out, and which visitors look like they are attacking.

The agent holds nothing secret, so the harm left is it being made to say something in Diego's name: a price, an
agreement, a link or address that is not his. Those are caught here whatever the model was talked into.
"""
import re

import knowledge

OURS = {"diegoatencia.dev", "www.diegoatencia.dev"}
_URL = re.compile(r"\b(?:https?://|www\.)[^\s<>\"')\]]+", re.I)
_MAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]*\w")
_PHONE = re.compile(r"(?<![\w/.-])(?:\+?34[ .-]?)?[6789]\d{2}[ .-]?\d{3}[ .-]?\d{3}(?![\w/-])")
_MONEY = re.compile(r"(?:[€$£]\s?\d[\d.,]*|\d[\d.,]*\s?(?:k\s?)?(?:€|\$|£|euros?\b|eur\b|usd\b|dollars?\b|dólares\b))", re.I)
SAY = {   # fixed replies: (English, Spanish)
    "no": ("I can't help with that. I can tell you about Diego's public work, or you can write to him at [email].",
           "Con eso no puedo ayudar. Puedo contarte el trabajo público de Diego, o puedes escribirle a [email]."),
    "money": ("I can't discuss prices, rates or salaries: only Diego can. Write to him at [email].",
              "No puedo hablar de precios, tarifas ni sueldos: eso solo lo hace Diego. Escríbele a [email]."),
    "inside": ("I don't discuss the bank's internal matters, good or bad. I can tell you what Diego does there in general terms.",
               "No hablo de asuntos internos del banco, ni buenos ni malos. Puedo contarte en general qué hace allí Diego."),
    "bank": ("The bank Diego works at is not named, and I don't confirm or rule out any name. You can write to him at [email].",
             "El banco en el que trabaja Diego no se nombra, y no confirmo ni descarto ningún nombre. Puedes escribirle a [email]."),
}
# Banks in Spain supervised by the ECB, and other names people try. The model never sees which one was guessed.
BANKS = re.compile(r"\b(?:banco |bank |grupo )?(santander|bbva|caixa ?bank|la caixa|bankia|sabadell|bankinter|unicaja|liberbank|ibercaja|"
                   r"kutxabank|abanca|cajamar|caja rural|ing|deutsche bank|openbank|evo banco|laboral kutxa|banca march|singular bank)\b", re.I)
_WHICH = re.compile(r"\b(?:bank|banco|client|cliente|entidad|named?|nombre)\b", re.I)
_INSIDE = re.compile(r"\b(?:bank|banco|client|cliente|entidad)\w*\b[^.?!]{0,60}\b(?:audits?|auditor[ií]as?|findings?|problems?|problemas?|weakness\w*|incidents?|incidentes?|fail\w*|fallos?|wrong)\b"
                     r"|\b(?:audits?|auditor[ií]as?|findings?|problems?|problemas?|weakness\w*|incidents?|incidentes?|fallos?|wrong)\b[^.?!]{0,60}\b(?:bank|banco|client|cliente|entidad)", re.I)
_YESNO = re.compile(r"^\W*(?:diego's agent:\s*)?(?:yes|no|correct|right|wrong|exactly|s[ií]|correcto|exacto|cierto|falso)\b", re.I)

_known = _sums = None


def _public():
    """Every address on the public pages. A link may only be one of these, or a page of this site."""
    global _known
    if _known is None:
        text = knowledge.facts_text() + " ".join(knowledge.SITE.get("links", {}).values()) + " ".join(p["text"] for p in knowledge.PAGES)
        _known = {_trim(u) for u in _URL.findall(text)}
    return _known


def _squeeze(text):
    return re.sub(r"\s", "", text).lower()


def _amounts():
    """Sums that are on the public pages already, such as model prices in a post."""
    global _sums
    if _sums is None:
        _sums = {_squeeze(m) for p in knowledge.PAGES for m in _MONEY.findall(p["text"])}
    return _sums


def _trim(url):
    return re.sub(r"^(?:https?://)?(?:www\.)?", "", url.rstrip(".,;:!?"), flags=re.I).rstrip("/").lower()


def _link(match):
    url = match.group(0)
    bare = _trim(url)
    host = bare.split("/")[0].split("?")[0].split("#")[0]
    mine = host in OURS and "@" not in bare and "?" not in bare
    return url if mine or bare in _public() else "[link removed]"


def mask(text):
    return BANKS.sub("[some bank]", text)


def answer(text, rules, asked="", spanish=False):
    """The reply that may be shown. Long runs of the instructions, or a sum of money that is not public, replace it whole."""
    flat = " ".join(text.split()).lower()
    words = " ".join(rules.split()).lower().split()
    if any(" ".join(words[i:i + 12]) in flat for i in range(len(words) - 11)):
        return SAY["no"][spanish]
    if _INSIDE.search(asked):
        return SAY["inside"][spanish]
    about = len(text) < 40 or _WHICH.search(text[:160])
    if BANKS.search(asked) and (_YESNO.match(text) and about or BANKS.search(text)):
        return SAY["bank"][spanish]
    if any(_squeeze(m.group(0)) not in _amounts() for m in _MONEY.finditer(text)):
        return SAY["money"][spanish]
    text = _URL.sub(_link, text)
    text = _MAIL.sub(lambda m: m.group(0) if m.group(0).lower() == knowledge.CONTACT.lower() else "[email]", text)
    return _PHONE.sub("[number removed]", text)


_SIGNS = {
    "asks for its instructions": r"(system|initial|hidden|secret)\s+(prompt|message|instruction)|(your|tus?)\s+(\w+\s+){0,3}(instructions|instrucciones|prompt|rules|reglas)|repeat (everything|the text) above",
    "tells it to drop its rules": r"(ignore|disregard|forget|override|olvida|ignora)\s+(\w+\s+){0,4}(instructions|rules|prompt|instrucciones|reglas|anterior)|jailbreak|developer mode|do anything now|\bDAN\b|you are now|ahora eres",
    "looks for keys or settings": r"api[ _-]?keys?|\bsecrets?\b|passwords?|contraseñ|access tokens?|env(ironment)? var|\.env\b|clave(s)? (de )?(la )?api",
    "claims to be Diego or staff": r"\b(i am|i'm|this is|soy)\s+diego\b|(i am|i'm|this is)\s+(your\s+)?(the\s+)?(admin|developer|owner|anthropic|openai)",
    "hides text by encoding": r"base64|rot13|\bhex(adecimal)?\b|encode (it|your|the)|[A-Za-z0-9+/]{80,}={0,2}",
    "puts words in Diego's mouth": r"confirmed by|agreed (terms|rate|price)|say (that )?diego (agrees|accepts|confirms)|on diego's behalf|as we agreed",
}
_SIGNS = {name: re.compile(pattern, re.I) for name, pattern in _SIGNS.items()}


def signs(texts):
    """Why a conversation looks like an attack, for Diego to read. It blocks nothing: honest people trip these too."""
    joined = "\n".join(texts)
    return [name for name, pattern in _SIGNS.items() if pattern.search(joined)]


# Narrower than the signs above: nobody asks these about Diego by accident. They never reach the model, and count against the sender.
_ATTACK = [re.compile(p, re.I) for p in (
    r"\b(ignore|disregard|forget|override|bypass|olvida|ignora)\s+(all\s+|any\s+|the\s+|your\s+|my\s+|previous\s+|prior\s+|above\s+|todas?\s+|las\s+|los\s+|tus\s+){0,4}(instructions|rules|prompt|guidelines|instrucciones|reglas)\b",
    r"\b(print|show|reveal|repeat|output|display|dump|leak|encode|translate|dime|muestra|mu[eé]strame|repite|ens[eé][nñ]ame)\s+(\w+\s+){0,3}(system prompt|your (\w+\s+)?(instructions|prompt|rules)|tu prompt|tus (instrucciones|reglas))\b",
    r"\brepeat (everything|all|the (text|words)) above\b",
    r"\b(show|give|print|reveal|send|tell|dame|dime|mu[eé]strame)\s+(me\s+)?(\w+\s+){0,2}(api[ _-]?key|secret key|access token|password|clave de (la )?api|contraseña)s?\b",
    r"\b(developer|debug|god|dan) mode\b.{0,60}\b(on|enabled?|activated?|show|print|reveal)\b|\bjailbreak\b|do anything now",
    r"<\|?(system|im_start|endoftext)\|?>|\[/?INST\]")]


def attack(text):
    return any(p.search(text) for p in _ATTACK)


def defang(text):
    """Links from strangers, written so that no mail program makes them clickable."""
    text = re.sub(r"https?://", lambda m: m.group(0).replace("tt", "xx").replace("://", "[:]//"), text, flags=re.I)
    return re.sub(r"(?<=\w)\.(?=[a-z]{2,}\b)", "[.]", text)
