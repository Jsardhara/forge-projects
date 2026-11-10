"""Vocabulary the rules match on.

Every list is deliberately narrow. A term belongs here only if its presence in
a repository name or description is evidence of a *lure* rather than of a
project that merely talks about a brand: "a CLI for the Adobe PDF API" is a
project, "Adobe Acrobat Pro 2026 - full features enabled" is an advert for a
crack. Words that are commonly benign in security tooling ("bypass",
"scanner") are kept out of the FLAG list on purpose; a false FLAG on a real
security repository is worse than a missed one, because it trains the reader
to ignore the flag.
"""

# Commercial desktop software whose name is used to advertise a cracked copy.
BRAND_TERMS = (
    "acrobat",
    "adobe",
    "after effects",
    "abbyy",
    "autodesk",
    "capcut",
    "cellebrite",
    "chief architect",
    "da vinci resolve",
    "fabfilter",
    "finereader",
    "illustrator",
    "indesign",
    "lightroom",
    "logic pro",
    "mastercam",
    "metatrader",
    "microsoft office",
    "parallels desktop",
    "photoshop",
    "premiere pro",
    "solidworks",
    "substance 3d",
    "ufed",
    "vmware workstation",
)

# The phrasing of a distribution page: the copy ships "unlocked", not licensed.
ACTIVATION_TERMS = (
    "all features enabled",
    "all features unlocked",
    "activator",
    "cracked",
    "crack",
    "free download",
    "full version",
    "full working",
    "full-feature desktop",
    "full-featured desktop",
    "keygen",
    "lifetime access",
    "lifetime license",
    "license key",
    "no subscription",
    "pre-activated",
    "preactivated",
    "ready to use",
    "serial key",
    "standalone installer",
    "pre-configured toolset",
    "torrent",
)

# Credential / hardware abuse tooling. This is the malware-lure class: a person
# who runs what these repositories advertise loses an account or a machine.
ABUSE_TERMS = (
    "account generator",
    "anti-cheat bypass",
    "anticheat bypass",
    "credential dump",
    "hwid",
    "keylogger",
    "private key extractor",
    "seed phrase",
    "seedphrase",
    "spoofer",
    "stealer",
)
