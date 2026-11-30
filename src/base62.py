BASE62 = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

def encode(n):
    if not isinstance(n, int):
        raise TypeError("Base62 input must be an integer")
    if n < 0:
        raise ValueError("Base62 input must be non-negative")
    if n == 0:
        return "0"

    digits = []

    while n > 0:
        n, remainder = divmod(n, 62)
        digits.append(BASE62[remainder])

    return "".join(reversed(digits))


def decode(s):
    if not isinstance(s, str) or not s:
        raise ValueError("Base62 input must be a non-empty string")

    num = 0

    for char in s:
        if char not in BASE62:
            raise ValueError("Invalid Base62 character")

        num = num * 62 + BASE62.index(char)

    return num


base62_encode = encode
base62_decode = decode
