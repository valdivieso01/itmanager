"""
Django Storage backend for Vercel Blob (zero external dependencies).

Automatically activates when BLOB_READ_WRITE_TOKEN is set in the environment
(provisioned in 1 click via Vercel Dashboard -> Storage -> Create Blob Store).
Falls back cleanly to local filesystem storage in development.
"""

import json
import mimetypes
import os
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible


BLOB_API_BASE = "https://blob.vercel-storage.com"
BLOB_API_VERSION = "7"


def _get_blob_token():
    return os.environ.get("BLOB_READ_WRITE_TOKEN", "").strip()


def _extract_store_id(token):
    # Standard Vercel Blob token format: vercel_blob_rw_<storeId>_<randomSecret>
    parts = token.split("_")
    if len(parts) >= 4 and parts[0] == "vercel" and parts[1] == "blob":
        return parts[3].lower()
    return ""


@deconstructible
class VercelBlobStorage(Storage):
    """Persistent cloud storage backend using the Vercel Blob HTTP API."""

    def __init__(self, prefix="", token=None):
        self.prefix = prefix.strip("/")
        self._explicit_token = token

    @property
    def token(self):
        return self._explicit_token or _get_blob_token()

    @property
    def store_id(self):
        return _extract_store_id(self.token)

    def _clean_name(self, name):
        clean = str(name).replace("\\", "/").lstrip("/")
        if self.prefix and not clean.startswith(self.prefix + "/"):
            clean = f"{self.prefix}/{clean}"
        return clean

    def _blob_url(self, clean_name):
        base = os.environ.get("BLOB_BASE_URL", "").rstrip("/")
        if not base and self.store_id:
            base = f"https://{self.store_id}.public.blob.vercel-storage.com"
        encoded_path = urllib.parse.quote(clean_name, safe="/")
        return f"{base}/{encoded_path}" if base else f"/{encoded_path}"

    def _save(self, name, content):
        clean_name = self._clean_name(name)
        if hasattr(content, "seek"):
            try:
                content.seek(0)
            except Exception:
                pass
        data = content.read()
        if isinstance(data, str):
            data = data.encode("utf-8")

        content_type, _ = mimetypes.guess_type(clean_name)
        content_type = content_type or "application/octet-stream"

        encoded_path = urllib.parse.quote(clean_name, safe="/")
        upload_url = f"{BLOB_API_BASE}/{encoded_path}"

        req = urllib.request.Request(
            upload_url,
            data=data,
            method="PUT",
            headers={
                "Authorization": f"Bearer {self.token}",
                "x-api-version": BLOB_API_VERSION,
                "x-content-type": content_type,
                "x-add-random-suffix": "0",
                "x-allow-overwrite": "1",
                "x-cache-control-max-age": "3600",
            },
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            resp.read()

        # Return relative name (without duplicating prefix if already handled)
        if self.prefix and clean_name.startswith(self.prefix + "/"):
            return clean_name[len(self.prefix) + 1:]
        return clean_name

    def _open(self, name, mode="rb"):
        url = self.url(name)
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=30) as resp:
            return ContentFile(resp.read(), name=name)

    def delete(self, name):
        if not name or not self.token:
            return
        url = self.url(name)
        payload = json.dumps({"urls": [url]}).encode("utf-8")
        req = urllib.request.Request(
            f"{BLOB_API_BASE}/delete",
            data=payload,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.token}",
                "x-api-version": BLOB_API_VERSION,
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                resp.read()
        except Exception:
            pass

    def exists(self, name):
        # Allow overwriting deterministically without extra HEAD latency
        return False

    def url(self, name):
        if not name:
            return ""
        if str(name).startswith(("http://", "https://")):
            return str(name)
        return self._blob_url(self._clean_name(name))

    def size(self, name):
        try:
            req = urllib.request.Request(self.url(name), method="HEAD")
            with urllib.request.urlopen(req, timeout=10) as resp:
                return int(resp.headers.get("Content-Length", 0))
        except Exception:
            return 0


def get_private_storage(subdir, base_url):
    """Return VercelBlobStorage when BLOB_READ_WRITE_TOKEN is configured, else PrivateFileSystemStorage."""
    if _get_blob_token():
        return VercelBlobStorage(prefix=subdir)
    from private_storage.storage.files import PrivateFileSystemStorage
    return PrivateFileSystemStorage(
        location=os.path.join(
            getattr(settings, "PRIVATE_STORAGE_ROOT", os.path.join(settings.BASE_DIR, "media")),
            subdir,
        ),
        base_url=base_url,
    )
