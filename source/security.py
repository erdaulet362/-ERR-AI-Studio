"""Same single-owner login as V8. Render always requires a password."""
import base64, os, secrets

def authorized(header):
    password = os.getenv('STUDIO_PASSWORD', '')
    if not password:
        return not os.getenv('RENDER') and os.getenv('STUDIO_HOST','127.0.0.1') in ('127.0.0.1','localhost','::1')
    expected = b'Basic ' + base64.b64encode(('studio:' + password).encode())
    return secrets.compare_digest(header.encode(), expected)
