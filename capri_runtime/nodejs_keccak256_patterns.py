"""Node.js Keccak256 patterns core (S559).

Deterministic, stdlib-only model of ECC's `nodejs-keccak256` skill:
Ethereum address and signature cryptography workflow in Node.js —
Keccak-256 hashing, public-key to address derivation, function
selectors, message hashing, EIP-712 signing, and storage-slot
computation. The adoptable deterministic core is the
**classification, idiom selection, anti-pattern detection, and
review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> keccak area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented
  anti-patterns (sha3 instead of keccak, wrong library, hardcoded
  secret, unverified pubkey, public key without validation, no
  selector check, keccak without padding awareness);
* ``NodejsKeccak256Review`` / ``review_nodejs_keccak256_code(code)``
  -> a deterministic review; ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
    "AREA_HASH", "AREA_ADDRESS", "AREA_SIGN", "AREA_SLOT", "AREA_LIB", "AREA_VALIDATE",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "NodejsKeccak256Review", "review_nodejs_keccak256_code", "format_review",
]

AREA_HASH = "keccak_hashing"
AREA_ADDRESS = "address_derivation"
AREA_SIGN = "message_signing"
AREA_SLOT = "storage_slots"
AREA_LIB = "library_selection"
AREA_VALIDATE = "input_validation"

PATTERN_AREAS: Dict[str, str] = {
    AREA_HASH: "Keccak hashing: hash(data) with Keccak-256, not SHA-3-256",
    AREA_ADDRESS: "Address derivation: uncompressed public key to 20-byte address via keccak256",
    AREA_SIGN: "Message signing: hash the message, sign with the key, use EIP-712 where required",
    AREA_SLOT: "Storage slots: compute keccak256(pad(key) ++ pad(slot))",
    AREA_LIB: "Library selection: ethers.js, viem, or web3.js, never Node's crypto sha3-256",
    AREA_VALIDATE: "Input validation: check pubkey format, checksum addresses, and selector values",
}

IDIOMS: Dict[str, str] = {
    AREA_HASH: "Use keccak256(data), not crypto sha3-256",
    AREA_ADDRESS: "Derive addresses from the uncompressed public key with keccak256",
    AREA_SIGN: "Hash the message and sign with the key",
    AREA_SLOT: "Compute storage slots with keccak256 of padded key and slot",
    AREA_LIB: "Choose ethers, viem, or web3, never Node crypto sha3-256",
    AREA_VALIDATE: "Validate pubkeys, checksums, and selectors before use",
}


def _sha3_instead(code: str) -> bool:
    return bool(re.search(r"(?i)(sha3|keccak)", code)) and bool(
        re.search(r"(?i)(sha3.*instead.*keccak|use.*sha3.*keccak|sha3.*as.*keccak|sha3.*-?256.*keccak)", code)
    ) and not bool(re.search(r"(?i)(keccak.*not.*sha3|keccak256.*not.*sha3)", code))


def _wrong_library(code: str) -> bool:
    return bool(re.search(r"(?i)(library|crypto|ethers|viem|web3)", code)) and bool(
        re.search(r"(?i)(use.*crypto.*sha3.*keccak|wrong.*library|node.*crypto.*for.*ethereum)", code)
    ) and not bool(re.search(r"(?i)(ethers|viem|web3.js)", code))


def _hardcoded_secret(code: str) -> bool:
    return bool(re.search(r"(?i)(secret|private.?key|mnemonic)", code)) and bool(
        re.search(r"(?i)(hardcode.*secret|hardcode.*private.*key|secret.*in.*code|mnemonic.*in.*code)", code)
    ) and not bool(re.search(r"(?i)(secret.*from.*env|key.*from.*vault|env.*variable)", code))


def _unverified_pubkey(code: str) -> bool:
    return bool(re.search(r"(?i)(pubkey|public.?key)", code)) and bool(
        re.search(r"(?i)(pubkey.*unverified|use.*pubkey.*without.*verify|no.*pubkey.*validation)", code)
    ) and not bool(re.search(r"(?i)(verify.*pubkey|validate.*pubkey|check.*pubkey)", code))


def _pubkey_no_validation(code: str) -> bool:
    return bool(re.search(r"(?i)(public.?key|checksum|address)", code)) and bool(
        re.search(r"(?i)(public.?key.*without.*validation|address.*without.*checksum|no.*checksum)", code)
    ) and not bool(re.search(r"(?i)(validate.*address|checksum.*address|check.*checksum)", code))


def _no_selector_check(code: str) -> bool:
    return bool(re.search(r"(?i)(selector|function.*signature)", code)) and bool(
        re.search(r"(?i)(no.*selector.*check|selector.*without.*check|skip.*selector.*check)", code)
    ) and not bool(re.search(r"(?i)(check.*selector|selector.*check.*done|verify.*selector)", code))


def _keccak_no_padding(code: str) -> bool:
    return bool(re.search(r"(?i)(keccak|padding)", code)) and bool(
        re.search(r"(?i)(keccak.*without.*padding.*aware|no.*padding.*aware|padding.*ignored.*keccak)", code)
    ) and not bool(re.search(r"(?i)(padding.*aware.*before|pad.*before.*keccak)", code))


ANTI_PATTERNS: Dict[str, str] = {
    "sha3_instead": "Using SHA-3-256 where Keccak-256 is required",
    "wrong_library": "Using Node crypto or a wrong library for Ethereum crypto",
    "hardcoded_secret": "Hard-coding private keys or secrets in code",
    "unverified_pubkey": "Using a public key without verification",
    "pubkey_no_validation": "Skipping address or public-key validation",
    "no_selector_check": "Skipping function-selector checks",
    "keccak_no_padding": "Hashing with keccak without padding awareness",
}
_ANTI_CHECKS = {
    "sha3_instead": _sha3_instead,
    "wrong_library": _wrong_library,
    "hardcoded_secret": _hardcoded_secret,
    "unverified_pubkey": _unverified_pubkey,
    "pubkey_no_validation": _pubkey_no_validation,
    "no_selector_check": _no_selector_check,
    "keccak_no_padding": _keccak_no_padding,
}


def classify_pattern_area(concern: str) -> str:
    c = concern.strip().lower().replace("_", " ")
    signals = {
        AREA_HASH: ("keccak hashing", "keccak", "hash", "sha3"),
        AREA_ADDRESS: ("address derivation", "address", "pubkey", "public key"),
        AREA_SIGN: ("message signing", "signing", "eip-712", "signature"),
        AREA_SLOT: ("storage slots", "slot", "mapping"),
        AREA_LIB: ("library selection", "library", "ethers", "viem", "web3"),
        AREA_VALIDATE: ("input validation", "validation", "checksum", "selector"),
    }
    for area in (AREA_HASH, AREA_ADDRESS, AREA_SIGN, AREA_SLOT, AREA_LIB, AREA_VALIDATE):
        if any(sig in c for sig in signals[area]):
            return area
    return AREA_HASH


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_HASH])


def detect_anti_pattern(code: str) -> List[str]:
    found: List[str] = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            found.append(name)
    return found


@dataclass(frozen=True)
class NodejsKeccak256Review:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_nodejs_keccak256_code(code: str) -> NodejsKeccak256Review:
    area = classify_pattern_area(code)
    return NodejsKeccak256Review(area=area, anti_patterns=tuple(detect_anti_pattern(code)), idiom=select_idiom(area))


def format_review(review: NodejsKeccak256Review) -> str:
    lines = ["# Node.js Keccak256 Review", ""]
    lines.append(f"- area: {review.area}")
    lines.append(f"- idiom: {review.idiom}")
    lines.append(f"- anti-patterns: {', '.join(review.anti_patterns)}" if review.anti_patterns else "- anti-patterns: none")
    return "\n".join(lines) + "\n"
