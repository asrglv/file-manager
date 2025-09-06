from django.contrib.auth import password_validation
from rest_framework import serializers
from accounts.models import User


class UserAdminSerializer(serializers.ModelSerializer):
    """
    Serializer for the User model.

    Used only for users with superuser permissions.
    """
    class Meta:
        model = User
        fields = '__all__'

    def get_fields(self):
        fields = super().get_fields()
        fields.pop('password')
        return fields


class UserReadSerializer(serializers.ModelSerializer):
    """
    Serializer for the User model.

    Used for representing users.
    """
    class Meta:
        model = User
        fields = ['id', 'email', 'created_at']


class UserCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for the User model.

    Used for creating users.
    """
    password = serializers.CharField(write_only=True, required=True,
                                     style={'input_type': 'password'})
    confirm_password = serializers.CharField(write_only=True, required=True,
                                             style={'input_type': 'password'})

    class Meta:
        model = User
        fields = ['id', 'email', 'password', 'confirm_password']

    def validate_password(self, value):
        try:
            password_validation.validate_password(value)
        except password_validation.ValidationError as e:
            raise serializers.ValidationError(e)
        return value

    def validate_confirm_password(self, value):
        password = self.initial_data.get('password')
        if value != password:
            raise serializers.ValidationError('Passwords do not match.')
        return value

    def create(self, validated_data):
        validated_data.pop('confirm_password')
        return User.objects.create_user(**validated_data)


class UserChangePasswordSerializer(serializers.Serializer):
    """
    Serializer for changing password.
    """
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    def validate_current_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate(self, attrs):
        new_password = attrs['new_password']
        confirm_password = attrs['confirm_password']
        password_validation.validate_password(new_password)
        if new_password != confirm_password:
            raise serializers.ValidationError(
                'New password and confirmation password do not match.'
            )
        return attrs

    def save(self, **kwargs):
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save()
        return user