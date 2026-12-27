import hashlib
from typing import Dict, List, Optional

EMPTY_RFC9162_ROOT = hashlib.sha256(b"").hexdigest()
EMPTY_TREE_ROOT = EMPTY_RFC9162_ROOT


def _hash_leaf(leaf_hex: str) -> bytes:
    """Domain-separated SHA-256 leaf hash (0x00 prefix)."""
    return hashlib.sha256(b"\x00" + bytes.fromhex(leaf_hex)).digest()


def _hash_node(left: bytes, right: bytes) -> bytes:
    """Domain-separated SHA-256 internal node hash (0x01 prefix)."""
    return hashlib.sha256(b"\x01" + left + right).digest()


def _largest_power_of_two_less_than(n: int) -> int:
    """Return k = 2^floor(log2(n-1)), the largest power of 2 strictly less than n (n > 1)."""
    return 1 << ((n - 1).bit_length() - 1)


def _mth_bytes(leaves: List[bytes]) -> bytes:
    """Compute raw 32-byte RFC 9162 Merkle Tree Hash (MTH) over pre-decoded leaf bytes."""
    n = len(leaves)
    if n == 0:
        return hashlib.sha256(b"").digest()
    if n == 1:
        return hashlib.sha256(b"\x00" + leaves[0]).digest()
    k = _largest_power_of_two_less_than(n)
    return _hash_node(_mth_bytes(leaves[:k]), _mth_bytes(leaves[k:]))


def compute_rfc9162_root(leaf_hashes: List[str]) -> str:
    """Compute the RFC 9162 unbalanced binary Merkle Tree Hash (hex) over ordered leaf hex digests."""
    if not leaf_hashes:
        return EMPTY_RFC9162_ROOT
    leaves = [bytes.fromhex(h) for h in leaf_hashes]
    return _mth_bytes(leaves).hex()


def _subproof(m: int, leaves: List[bytes], complete_subtree: bool) -> List[bytes]:
    """RFC 9162 §2.1.4.1 SUBPROOF(m, D[0:n], b) returning raw 32-byte proof nodes."""
    n = len(leaves)
    if m == n:
        return [] if complete_subtree else [_mth_bytes(leaves)]
    k = _largest_power_of_two_less_than(n)
    if m <= k:
        return _subproof(m, leaves[:k], complete_subtree) + [_mth_bytes(leaves[k:])]
    return _subproof(m - k, leaves[k:], False) + [_mth_bytes(leaves[:k])]


def generate_rfc9162_consistency_proof(leaf_hashes: List[str], first_size: int) -> List[str]:
    """
    Generate an RFC 9162 §2.1.4.1 Merkle consistency proof showing that the tree
    of size len(leaf_hashes) is an append-only extension of the tree of size first_size.
    """
    second_size = len(leaf_hashes)
    if first_size < 0 or first_size > second_size:
        raise ValueError(f"Invalid tree sizes: first_size={first_size}, second_size={second_size}")
    if first_size == 0 or first_size == second_size:
        return []
    leaves = [bytes.fromhex(h) for h in leaf_hashes]
    return [node.hex() for node in _subproof(first_size, leaves, True)]


def verify_rfc9162_consistency_proof(
    first_size: int,
    second_size: int,
    first_root: str,
    second_root: str,
    proof: List[str],
) -> bool:
    """
    Verify an RFC 9162 §2.1.4.2 Merkle consistency proof between first_size and second_size.
    Rejects invalid sizes, malformed hex, extra/missing/reordered proof nodes, and forks.
    """
    if first_size < 0 or second_size < 0 or first_size > second_size:
        return False

    try:
        first_root_bytes = bytes.fromhex(first_root)
        second_root_bytes = bytes.fromhex(second_root)
        if len(first_root_bytes) != 32 or len(second_root_bytes) != 32:
            return False
        proof_bytes = [bytes.fromhex(p) for p in proof]
        if any(len(p) != 32 for p in proof_bytes):
            return False
    except (ValueError, TypeError):
        return False

    if first_size == 0:
        if first_root_bytes.hex() != EMPTY_RFC9162_ROOT:
            return False
        if second_size == 0:
            return second_root_bytes.hex() == EMPTY_RFC9162_ROOT and len(proof_bytes) == 0
        return len(proof_bytes) == 0

    if first_size == second_size:
        return len(proof_bytes) == 0 and first_root_bytes == second_root_bytes

    if not proof_bytes:
        return False

    fn = first_size - 1
    sn = second_size - 1
    while fn & 1:
        fn >>= 1
        sn >>= 1

    idx = 0
    if fn == 0:
        fr = first_root_bytes
        sr = first_root_bytes
    else:
        fr = proof_bytes[0]
        sr = proof_bytes[0]
        idx = 1

    while idx < len(proof_bytes):
        if sn == 0:
            return False
        c = proof_bytes[idx]
        idx += 1
        if (fn & 1) or (fn == sn):
            fr = _hash_node(c, fr)
            sr = _hash_node(c, sr)
            while fn != 0 and (fn & 1) == 0:
                fn >>= 1
                sn >>= 1
        else:
            sr = _hash_node(sr, c)
        fn >>= 1
        sn >>= 1

    return sn == 0 and fr == first_root_bytes and sr == second_root_bytes


def compute_merkle_root(leaf_hashes: List[str]) -> str:
    """Compute the canonical RFC 9162 SHA-256 Merkle root from ordered document SHA-256 hex hashes."""
    return compute_rfc9162_root(leaf_hashes)


def _inclusion_path(m: int, leaves: List[bytes]) -> List[Dict[str, str]]:
    """RFC 9162 §2.1.3.1 PATH(m, D[0:n]) returning sibling steps from leaf to root."""
    n = len(leaves)
    if n <= 1:
        return []
    k = _largest_power_of_two_less_than(n)
    if m < k:
        return _inclusion_path(m, leaves[:k]) + [
            {"hash": _mth_bytes(leaves[k:]).hex(), "position": "right"}
        ]
    return _inclusion_path(m - k, leaves[k:]) + [
        {"hash": _mth_bytes(leaves[:k]).hex(), "position": "left"}
    ]


def get_inclusion_proof(leaf_hashes: List[str], target_index: int) -> List[Dict[str, str]]:
    """Generate an RFC 9162 §2.1.3.1 Merkle inclusion proof for the leaf at target_index."""
    if not leaf_hashes or target_index < 0 or target_index >= len(leaf_hashes):
        return []
    leaves = [bytes.fromhex(h) for h in leaf_hashes]
    return _inclusion_path(target_index, leaves)


def verify_inclusion_proof(
    leaf_hex: str,
    proof: List[Dict[str, str]],
    expected_root: str,
    index: Optional[int] = None,
    tree_size: Optional[int] = None,
) -> bool:
    """
    Verify an RFC 9162 §2.1.3.2 Merkle inclusion proof against expected_root.
    When index and tree_size are supplied, strictly enforces RFC 9162 bit-path positions.
    """
    try:
        current = _hash_leaf(leaf_hex)
        if index is not None and tree_size is not None:
            if index < 0 or tree_size <= 0 or index >= tree_size:
                return False
            if tree_size == 1:
                return len(proof) == 0 and current.hex() == expected_root
            fn = index
            sn = tree_size - 1
            for step in proof:
                if sn == 0:
                    return False
                sibling = bytes.fromhex(step["hash"])
                if len(sibling) != 32:
                    return False
                if (fn & 1) or (fn == sn):
                    if step.get("position") not in (None, "left"):
                        return False
                    current = _hash_node(sibling, current)
                    while fn != 0 and (fn & 1) == 0:
                        fn >>= 1
                        sn >>= 1
                else:
                    if step.get("position") not in (None, "right"):
                        return False
                    current = _hash_node(current, sibling)
                fn >>= 1
                sn >>= 1
            return sn == 0 and current.hex() == expected_root

        for step in proof:
            sibling = bytes.fromhex(step["hash"])
            if len(sibling) != 32:
                return False
            if step["position"] == "right":
                current = _hash_node(current, sibling)
            elif step["position"] == "left":
                current = _hash_node(sibling, current)
            else:
                return False
        return current.hex() == expected_root
    except (ValueError, KeyError, TypeError):
        return False
