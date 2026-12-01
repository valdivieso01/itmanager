"""
Django Storage backend for Vercel Blob with Private Store support (zero external dependencies).

Automatically activates when BLOB_READ_WRITE_TOKEN is set in the environment
(provisioned via Vercel Dashboard -> Storage -> Create Blob Store -> Private).
All files are served through an authenticated Django route (/blob-media/...)
that verifies login and user/group ownership before streaming from Vercel Blob.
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
from django.http import Http404, HttpResponse
from django.utils.deconstruct import deconstructible


BLOB_API_BASE = "https://blob.vercel-storage.com"
BLOB_API_VERSION = "7"


def _get_blob_token():
    return os.environ.get("BLOB_READ_WRITE_TOKEN", "").strip()


def _get_blob_access():
    # Default to 'private' for IT Manager security (supports 'public' if explicitly set)
    val = os.environ.get("BLOB_ACCESS", "private").strip().lower()
    return "public" if val == "public" else "private"


def _extract_store_id(token):
    # Standard Vercel Blob token format: vercel_blob_rw_<storeId>_<randomSecret>
    parts = token.split("_")
    if len(parts) >= 4 and parts[0] == "vercel" and parts[1] == "blob":
        return parts[3].lower()
    return ""


def _build_remote_blob_url(clean_name, token=None):
    token = token or _get_blob_token()
    base = os.environ.get("BLOB_BASE_URL", "").rstrip("/")
    if not base:
        store_id = _extract_store_id(token)
        access = _get_blob_access()
        if store_id:
            base = f"https://{store_id}.{access}.blob.vercel-storage.com"
    encoded_path = urllib.parse.quote(clean_name, safe="/")
    return f"{base}/{encoded_path}" if base else f"/{encoded_path}"


@deconstructible
class VercelBlobStorage(Storage):
    """Persistent private cloud storage backend using the Vercel Blob HTTP API."""

    def __init__(self, prefix="", token=None):
        self.prefix = prefix.strip("/")
        self._explicit_token = token

    @property
    def token(self):
        return self._explicit_token or _get_blob_token()

    def _clean_name(self, name):
        clean = str(name).replace("\\", "/").lstrip("/")
        if self.prefix and not clean.startswith(self.prefix + "/"):
            clean = f"{self.prefix}/{clean}"
        return clean

    def _remote_url(self, clean_name):
        return _build_remote_blob_url(clean_name, self.token)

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
        access = _get_blob_access()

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
                "x-vercel-blob-access": access,
                "x-add-random-suffix": "0",
                "x-allow-overwrite": "1",
                "x-cache-control-max-age": "3600",
            },
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            resp.read()

        if self.prefix and clean_name.startswith(self.prefix + "/"):
            return clean_name[len(self.prefix) + 1:]
        return clean_name

    def _open(self, name, mode="rb"):
        clean_name = self._clean_name(name)
        remote_url = self._remote_url(clean_name)
        headers = {}
        if _get_blob_access() == "private":
            headers["Authorization"] = f"Bearer {self.token}"
        req = urllib.request.Request(remote_url, method="GET", headers=headers)
        with urllib.request.urlopen(req, timeout=30) as resp:
            return ContentFile(resp.read(), name=name)

    def delete(self, name):
        if not name or not self.token:
            return
        clean_name = self._clean_name(name)
        remote_url = self._remote_url(clean_name)
        payload = json.dumps({"urls": [remote_url]}).encode("utf-8")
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
        return False

    def url(self, name):
        if not name:
            return ""
        if str(name).startswith(("http://", "https://")):
            return str(name)
        clean_name = self._clean_name(name)
        if _get_blob_access() == "private":
            encoded = urllib.parse.quote(clean_name, safe="/")
            return f"/blob-media/{encoded}"
        return self._remote_url(clean_name)

    def size(self, name):
        try:
            clean_name = self._clean_name(name)
            headers = {}
            if _get_blob_access() == "private":
                headers["Authorization"] = f"Bearer {self.token}"
            req = urllib.request.Request(self._remote_url(clean_name), method="HEAD", headers=headers)
            with urllib.request.urlopen(req, timeout=10) as resp:
                return int(resp.headers.get("Content-Length", 0))
        except Exception:
            return 0


def serve_private_blob(request, path):
    """Authenticated proxy view that enforces user/group permissions before streaming a private Vercel Blob."""
    token = _get_blob_token()
    if not token or not request.user.is_authenticated:
        raise Http404()

    clean_path = path.replace("\\", "/").lstrip("/")
    if ".." in clean_path.split("/"):
        raise Http404()

    # Enforce per-user and per-group access control
    parts = clean_path.split("/")
    if parts[0] == "user-private" and len(parts) >= 2:
        if not request.user.is_superuser and request.user.username != parts[1]:
            raise Http404()
    elif parts[0] == "group-private" and len(parts) >= 2:
        from core.models import Group
        if not request.user.is_superuser:
            try:
                group_pk = int(parts[1])
            except ValueError:
                raise Http404()
            if not Group.objects.filter(pk=group_pk, members=request.user).exists():
                raise Http404()

    remote_url = _build_remote_blob_url(clean_path, token)
    req = urllib.request.Request(
        remote_url,
        method="GET",
        headers={"Authorization": f"Bearer {token}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read()
            content_type = resp.headers.get("Content-Type") or mimetypes.guess_type(clean_path)[0] or "application/octet-stream"
    except urllib.error.HTTPError:
        raise Http404()
    except Exception:
        raise Http404()

    response = HttpResponse(body, content_type=content_type)
    response["Cache-Control"] = "private, max-age=3600"
    return response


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
