"""Verify a wallet's EIP-191 "sign message" signature (what MetaMask's personal_sign makes).
Verification only, public data only: recovers the signer's address. No private keys."""
from nostr import P, N, G, _add, _mul  # same secp256k1 curve


def keccak256(data: bytes) -> bytes:
    """Ethereum's Keccak-256. hashlib.sha3_256 pads differently, so it cannot be used."""
    rate, mask = 136, (1 << 64) - 1
    pad = bytearray(data) + bytes(rate - len(data) % rate)
    pad[len(data)] ^= 0x01
    pad[-1] ^= 0x80
    rol = lambda v, n: ((v << n) | (v >> (64 - n))) & mask
    a = [0] * 25  # lane (x, y) is a[x + 5 * y]
    for off in range(0, len(pad), rate):
        for i in range(rate // 8):
            a[i] ^= int.from_bytes(pad[off + 8 * i:off + 8 * i + 8], "little")
        lfsr = 1
        for _ in range(24):
            c = [a[x] ^ a[x + 5] ^ a[x + 10] ^ a[x + 15] ^ a[x + 20] for x in range(5)]
            a = [a[i] ^ c[(i - 1) % 5] ^ rol(c[(i + 1) % 5], 1) for i in range(25)]
            x, y, lane = 1, 0, a[1]
            for t in range(24):  # rho and pi
                x, y = y, (2 * x + 3 * y) % 5
                lane, a[x + 5 * y] = a[x + 5 * y], rol(lane, (t + 1) * (t + 2) // 2 % 64)
            a = [a[i] ^ (~a[i - i % 5 + (i + 1) % 5] & a[i - i % 5 + (i + 2) % 5]) for i in range(25)]
            for j in range(7):  # iota
                lfsr = ((lfsr << 1) ^ ((lfsr >> 7) * 0x71)) % 256
                if lfsr & 2:
                    a[0] ^= 1 << ((1 << j) - 1)
    return b"".join(v.to_bytes(8, "little") for v in a[:4])


def digest(message: str) -> int:
    m = message.encode()
    return int.from_bytes(keccak256(b"\x19Ethereum Signed Message:\n%d" % len(m) + m), "big")


def address(point) -> str:
    return "0x" + keccak256(point[0].to_bytes(32, "big") + point[1].to_bytes(32, "big"))[-20:].hex()


def signer(message: str, signature: str):
    """Lower-case address that signed message, or None if the signature is malformed."""
    try:
        raw = bytes.fromhex(signature[2:])
    except ValueError:
        return None
    if len(raw) != 65:
        return None
    r, s, v = int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:64], "big"), raw[64]
    v = v - 27 if v >= 27 else v
    if not (0 < r < N and 0 < s < N and v in (0, 1)):
        return None
    y = pow(r ** 3 + 7, (P + 1) // 4, P)
    if (y * y - r ** 3 - 7) % P:
        return None
    y = y if y & 1 == v else P - y
    inv = pow(r, -1, N)
    q = _add(_mul((r, y), s * inv % N), _mul(G, -digest(message) * inv % N))
    return address(q) if q else None
