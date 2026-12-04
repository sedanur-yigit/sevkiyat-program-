"""Local session gate; not a replacement for operating-system security."""
import hmac
import secrets
import time

PASSWORD = '1234'


class Sessions:
    def __init__(self):
        self.tokens = set()
        self.failures = []

    def login(self, password):
        now = time.monotonic()
        self.failures = [t for t in self.failures if now - t < 30]
        if len(self.failures) >= 5:
            return None
        if not isinstance(password, str) or not hmac.compare_digest(password.encode(), PASSWORD.encode()):
            self.failures.append(now)
            return None
        self.failures.clear()
        token = secrets.token_urlsafe(32)
        self.tokens.add(token)
        return token

    def valid(self, token):
        return token in self.tokens

    def logout(self, token):
        self.tokens.discard(token)
