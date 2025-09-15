import magic, zipfile
from rest_framework import serializers
from files.models import File
from PIL import Image
from PyPDF2 import PdfReader
from docx import Document


FILE_SIZE_LIMIT = 10 * 1024 * 1024
FILE_SIZE_LIMIT_SHORT = 10


class ValidateFile:
    """
    A class for validating uploaded files based on:
    - File extension
    - MIME type
    - Specific formats (image, pdf, docx, zip)
    """
    def __init__(self, file):
        self.file = file
        self.extension = file.name.split('.')[-1]
        self.size = file.size
        self.expected_mimes = {
            'jpg': 'image/jpeg',
            'jpeg': 'image/jpeg',
            'png': 'image/png',
            'pdf': 'application/pdf',
            'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'zip': 'application/zip',
            'txt': 'text/plain',
        }

    def validate(self):
        self.validate_file_size()
        self.validate_extension()
        self.validate_mime()
        if self.extension in ['jpg', 'jpeg', 'png']:
            self.validate_image()
        elif self.extension == 'pdf':
            self.validate_pdf()
        elif self.extension == 'docx':
            self.validate_docx()
        elif self.extension == 'zip':
            self.validate_zip()

    def validate_file_size(self):
        if self.size > FILE_SIZE_LIMIT:
            raise serializers.ValidationError(
                f'The file size should not exceed {FILE_SIZE_LIMIT_SHORT} MB'
            )

    def validate_extension(self):
        if self.extension not in self.expected_mimes.keys():
            raise serializers.ValidationError('Extension is not supported')

    def validate_mime(self):
        """
        Extracts the MIME of a file using the 'python-magic' library.

        This method reads the file content using `magic.from_buffer()` to
        determine its MIME type. A determined MIME type is compared with valid types.
        """
        mime = magic.from_buffer(self.file.read(), mime=True)
        self.file.seek(0)
        if not mime == self.expected_mimes.get(self.extension, None):
            raise serializers.ValidationError('Mime does not match')

    def validate_image(self):
        """
        Verifies that the uploaded file is a valid image using the 'Pillow' (PIL) library.

        The method attempts to open the file with `Image.open()`.
        Then it calls `verify()`, which checks the image integrity.
        """
        try:
            image = Image.open(self.file)
            image.verify()
        except Exception as e:
            print(f'Validate image file failed: {e}')
            raise serializers.ValidationError('Invalid image file')

    def validate_pdf(self):
        """
        Validates that the uploaded file is a valid PDF using PyPDF2's PdfReader.

        This method attempts to open the file as a PDF document using `PdfReader`.
        If the file is a valid PDF document, it will open without errors.
        If the file is not a valid PDF file or is corrupted, a `ValidationError` will be raised.
        """
        try:
            PdfReader(self.file)
        except Exception as e:
            print(f'Validate pdf file failed: {e}')
            raise serializers.ValidationError('Invalid PDF file')

    def validate_docx(self):
        """
        Validates that the uploaded file is a valid DOCX file using the 'python-docx' library.

        This method attempts to open the file as a DOCX document using `Document`.
        If the file is a valid DOCX document, it will open without errors.
        If the file is not a valid DOCX file or is corrupted, a `ValidationError` will be raised.
        """
        try:
            Document(self.file)
        except Exception as e:
            print(f'Validate docx file failed: {e}')
            raise serializers.ValidationError('Invalid docx file')

    def validate_zip(self):
        """
        Validates that the uploaded file is a valid ZIP archive using the 'zipfile' module.

        This method attempts to open the file as a ZIP archive using `ZipFile`.
        If the file is a valid ZIP archive, it will open without errors.
        If the file is not a valid ZIP archive or is corrupted, a `ValidationError` will be raised.
        """
        try:
            with zipfile.ZipFile(self.file, 'r') as zip_ref:
                zip_ref.testzip()
        except Exception as e:
            print(f'Validate zip file failed: {e}')
            raise serializers.ValidationError('Invalid zip file')


class FileAdminReadSerializer(serializers.ModelSerializer):
    """
    Serializer for the File model.

    Used only by admins for representing files.
    """
    file = serializers.SerializerMethodField()
    owner = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = File
        fields = ['id', 'filename', 'file', 'size', 'owner',
                  'created_at', 'active']

    def get_file(self, obj):
        return obj.file.name


class FileAdminUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for the User model.

    Used only by admins for updating files.
    """

    class Meta:
        model = File
        fields = ['id', 'active']


class FileReadSerializer(serializers.ModelSerializer):
    """
    Serializer for the File model.

    Used for representing users.
    """
    class Meta:
        model = File
        fields = ['id', 'filename', 'size', 'created_at']


class FileCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for the File model.

    Used for creating files.
    """
    class Meta:
        model = File
        fields = ['id', 'file']

    def validate_file(self, value):
        ValidateFile(value).validate()
        return value

    def create(self, validated_data):
        validated_data['owner'] = self.context['request'].user
        return super().create(validated_data)


class DownloadFileSerializer(serializers.Serializer):
    file_id = serializers.PrimaryKeyRelatedField(
        queryset=File.objects.filter(active=True)
    )