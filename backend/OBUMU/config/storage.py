"""Yüklenen fotoğrafları Cloudinary'de saklayan Django depolama sınıfı.

Yalnızca CLOUDINARY_URL ortam değişkeni verildiğinde kullanılır (settings.STORAGES).
Kayıtta saklanan ad "klasör/benzersiz_id.uzantı" biçimindedir; adres bundan üretilir.
"""
import logging
import posixpath

import cloudinary
import cloudinary.uploader
import cloudinary.utils
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible

logger = logging.getLogger(__name__)


@deconstructible
class CloudinaryMediaStorage(Storage):
    folder_prefix = "obumu"

    def __init__(self):
        cloudinary.config(secure=True)  # CLOUDINARY_URL ortamdan okunur

    @staticmethod
    def _split(name):
        public_id, ext = posixpath.splitext(name)
        return public_id, ext.lstrip(".")

    def _save(self, name, content):
        folder = posixpath.dirname(name)
        if hasattr(content, "seek"):
            content.seek(0)
        result = cloudinary.uploader.upload(
            content,
            folder=posixpath.join(self.folder_prefix, folder) if folder else self.folder_prefix,
            resource_type="image",
            use_filename=False,
            unique_filename=True,
            overwrite=False,
        )
        return f"{result['public_id']}.{result['format']}"

    def get_available_name(self, name, max_length=None):
        return name  # benzersiz adı Cloudinary verir

    def exists(self, name):
        return False

    def url(self, name):
        public_id, ext = self._split(name)
        return cloudinary.utils.cloudinary_url(public_id, format=ext or None,
                                               secure=True)[0]

    def delete(self, name):
        if name:
            result = cloudinary.uploader.destroy(
                self._split(name)[0], resource_type="image", invalidate=True)
            if result.get("result") != "ok":
                logger.error("Cloudinary fotoğrafı silinemedi: %s (%s)",
                             name, result.get("result"))

    def size(self, name):
        return 0

    def _open(self, name, mode="rb"):
        raise NotImplementedError("Cloudinary dosyaları adresinden okunur.")
