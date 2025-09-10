import uuid, os
from django.db import models
from django.conf import settings


USER = settings.AUTH_USER_MODEL


def custom_upload_to(instance, filename):
    ext = filename.split('.')[-1]
    new_filename = f"{uuid.uuid4().hex}.{ext}"
    return f"upload/{instance.owner.email}/{new_filename}"

class File(models.Model):
    owner = models.ForeignKey(USER, on_delete=models.CASCADE,
                             related_name='files')
    filename = models.CharField(max_length=255, blank=False)
    file = models.FileField(upload_to=custom_upload_to)
    size = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        if self.pk is None:
            self.filename = self.file.file.name
        if self.file and self.size == 0:
            self.size = self.file.size
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.file:
            file_path = self.file.path
            if os.path.exists(file_path):
                os.remove(file_path)
        super().delete(*args, **kwargs)

    def __str__(self):
        return self.filename
