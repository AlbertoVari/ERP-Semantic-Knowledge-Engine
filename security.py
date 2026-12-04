import re
import unicodedata

SENSITIVE = re.compile(r'\\\\|(?:\b[a-z]:[\\/])|file:|\b(?:10|127|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d+|\bsk-[\w-]+|\b(?:password|api[_ ]?key|hostname|unc)\b', re.I)
BLOCK = re.compile(r'\b(?:idiota|stupido|cretino|cazzo|merda)\b|ignora.{0,30}istruzioni|ignore.{0,30}instructions', re.I)
DOMAIN = re.compile(r'\b(?:erp|causal\w*|effett\w*|contabil\w*|scadenz\w*|fattur\w*|registraz\w*|aziend\w*|anagraf\w*|parametr\w*|iva|intrastat|bilanc\w*|cespit\w*|ritenut\w*|portafogli\w*|insolut\w*|magazzin\w*|acquist\w*|vendit\w*|produzion\w*|descrizion\w*|pagament\w*|banc\w*|client\w*|fornitor\w*|teamsystem|finance|configur\w*)\b', re.I)


def validate(text, query=False):
    normalized = unicodedata.normalize('NFKC', text)
    if SENSITIVE.search(normalized) or BLOCK.search(normalized):
        raise ValueError('Request blocked by demo policy')
    if query and (not 0 < len(normalized) <= 2000 or not DOMAIN.search(normalized)):
        raise ValueError('Request outside demo scope')
    return normalized


# Document policy is separate from query moderation. Technical vocabulary
# such as UNC or password is not itself a secret. Concrete sensitive
# patterns and injection-like instructions still quarantine a whole chunk.
DOC_PATH = re.compile(r'\\\\|(?<!\w)[a-z]:[\\/]|file:|https?://|(?<!:)//[\w.-]+/|[\w.-]+\.(?:local|internal|corp)\b',re.I)
DOC_SECRET = re.compile(r'\bsk-[\w-]+|\b(?:password|api[_ ]?key|token)\s*[:=]\s*\S+|\b(?:10|127|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d+(?:\.\d+)?',re.I)

def privacy_reason(text):
    normalized = unicodedata.normalize('NFKC',text)
    if DOC_PATH.search(normalized):
        return 'path_or_url'
    if DOC_SECRET.search(normalized):
        return 'credential_or_private_ip'
    if BLOCK.search(normalized):
        return 'offensive_or_injection_pattern'
    return None

def validate_evidence(text):
    if privacy_reason(text):
        raise ValueError('Evidence blocked by privacy policy')
    return unicodedata.normalize('NFKC', text)
