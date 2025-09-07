from rest_framework import serializers
from files.models import File


class FileAdminReadSerializer(serializers.ModelSerializer):
    """
    Serializer for the File model.

    Used only by admins for representing files.
    """
    class Meta:
        model = File
        fields = '__all__'


class FileAdminUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for the User model.

    Used only by admins for updating files..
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
    Serializer for the User model.

    Used for creating users.
    """
    class Meta:
        model = File
        fields = ['id', 'file']

    def create(self, validated_data):
        validated_data['owner'] = self.context['request'].user
        return super().create(validated_data)