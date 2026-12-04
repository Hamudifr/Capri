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
"nodejs_keccak256_patterns_keccak_hashing_decision", "nodejs_keccak256_patterns_address_derivation_decision", "nodejs_keccak256_patterns_message_signing_decision", "nodejs_keccak256_patterns_storage_slots_decision", "nodejs_keccak256_patterns_library_selection_decision", "nodejs_keccak256_patterns_input_validation_decision", "nodejs_keccak256_patterns_anti_sha3_instead_decision", "nodejs_keccak256_patterns_anti_wrong_library_decision", "nodejs_keccak256_patterns_anti_hardcoded_secret_decision", "nodejs_keccak256_patterns_anti_unverified_pubkey_decision", "nodejs_keccak256_patterns_anti_pubkey_no_validation_decision", "nodejs_keccak256_patterns_anti_no_selector_check_decision", "nodejs_keccak256_patterns_anti_keccak_no_padding_decision", ]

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


def nodejs_keccak256_patterns_keccak_hashing_decision(ok: bool) -> dict:
    """Decide the keccak_hashing decision.

    Grounded in the nodejs_keccak256_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"keccak_hashing": bool, "reason": str}``.
    """
    if ok:
        return {"keccak_hashing": True, "reason": "Use keccak256(data), not crypto sha3-256"}
    return {"keccak_hashing": False, "reason": "the keccak_hashing idiom is not satisfied"}
def nodejs_keccak256_patterns_address_derivation_decision(ok: bool) -> dict:
    """Decide the address_derivation decision.

    Grounded in the nodejs_keccak256_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"address_derivation": bool, "reason": str}``.
    """
    if ok:
        return {"address_derivation": True, "reason": "Derive addresses from the uncompressed public key with keccak256"}
    return {"address_derivation": False, "reason": "the address_derivation idiom is not satisfied"}
def nodejs_keccak256_patterns_message_signing_decision(ok: bool) -> dict:
    """Decide the message_signing decision.

    Grounded in the nodejs_keccak256_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"message_signing": bool, "reason": str}``.
    """
    if ok:
        return {"message_signing": True, "reason": "Hash the message and sign with the key"}
    return {"message_signing": False, "reason": "the message_signing idiom is not satisfied"}
def nodejs_keccak256_patterns_storage_slots_decision(ok: bool) -> dict:
    """Decide the storage_slots decision.

    Grounded in the nodejs_keccak256_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"storage_slots": bool, "reason": str}``.
    """
    if ok:
        return {"storage_slots": True, "reason": "Compute storage slots with keccak256 of padded key and slot"}
    return {"storage_slots": False, "reason": "the storage_slots idiom is not satisfied"}
def nodejs_keccak256_patterns_library_selection_decision(ok: bool) -> dict:
    """Decide the library_selection decision.

    Grounded in the nodejs_keccak256_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"library_selection": bool, "reason": str}``.
    """
    if ok:
        return {"library_selection": True, "reason": "Choose ethers, viem, or web3, never Node crypto sha3-256"}
    return {"library_selection": False, "reason": "the library_selection idiom is not satisfied"}
def nodejs_keccak256_patterns_input_validation_decision(ok: bool) -> dict:
    """Decide the input_validation decision.

    Grounded in the nodejs_keccak256_patterns idiom for this area.

    Args:
        ok: whether the area idiom is satisfied.

    Returns:
        ``{"input_validation": bool, "reason": str}``.
    """
    if ok:
        return {"input_validation": True, "reason": "Validate pubkeys, checksums, and selectors before use"}
    return {"input_validation": False, "reason": "the input_validation idiom is not satisfied"}
def nodejs_keccak256_patterns_anti_sha3_instead_decision(clean: bool) -> dict:
    """Decide the nodejs_keccak256_patterns anti-sha3_instead decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using SHA-3-256 where Keccak-256 is required"}
    return {"clean": False, "reason": "anti-pattern present: Using SHA-3-256 where Keccak-256 is required"}
def nodejs_keccak256_patterns_anti_wrong_library_decision(clean: bool) -> dict:
    """Decide the nodejs_keccak256_patterns anti-wrong_library decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using Node crypto or a wrong library for Ethereum crypto"}
    return {"clean": False, "reason": "anti-pattern present: Using Node crypto or a wrong library for Ethereum crypto"}
def nodejs_keccak256_patterns_anti_hardcoded_secret_decision(clean: bool) -> dict:
    """Decide the nodejs_keccak256_patterns anti-hardcoded_secret decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hard-coding private keys or secrets in code"}
    return {"clean": False, "reason": "anti-pattern present: Hard-coding private keys or secrets in code"}
def nodejs_keccak256_patterns_anti_unverified_pubkey_decision(clean: bool) -> dict:
    """Decide the nodejs_keccak256_patterns anti-unverified_pubkey decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Using a public key without verification"}
    return {"clean": False, "reason": "anti-pattern present: Using a public key without verification"}
def nodejs_keccak256_patterns_anti_pubkey_no_validation_decision(clean: bool) -> dict:
    """Decide the nodejs_keccak256_patterns anti-pubkey_no_validation decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping address or public-key validation"}
    return {"clean": False, "reason": "anti-pattern present: Skipping address or public-key validation"}
def nodejs_keccak256_patterns_anti_no_selector_check_decision(clean: bool) -> dict:
    """Decide the nodejs_keccak256_patterns anti-no_selector_check decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Skipping function-selector checks"}
    return {"clean": False, "reason": "anti-pattern present: Skipping function-selector checks"}
def nodejs_keccak256_patterns_anti_keccak_no_padding_decision(clean: bool) -> dict:
    """Decide the nodejs_keccak256_patterns anti-keccak_no_padding decision.

    Args:
        clean: whether the anti-pattern is absent.

    Returns:
        ``{"clean": bool, "reason": str}``.
    """
    if clean:
        return {"clean": True, "reason": "the anti-pattern is absent: Hashing with keccak without padding awareness"}
    return {"clean": False, "reason": "anti-pattern present: Hashing with keccak without padding awareness"}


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
