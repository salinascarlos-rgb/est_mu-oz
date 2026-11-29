"""Utilidades compartidas por las pruebas de los módulos."""
from django.core.management import call_command

from users.models import User, Role, UserRole

MODULES = ['customers', 'suppliers', 'materials', 'purchases', 'sales', 'inventory', 'accounting', 'reporting']


def create_users():
    """Crea un administrador (permiso 2 en todo) y un usuario de solo lectura (permiso 1)."""
    call_command('seed_data', verbosity=0)
    admin = User.objects.create_user(username='admin_test', password='pass12345')
    UserRole.objects.create(user_id=admin, role=Role.objects.get(role_name='Administrador'))
    viewer = User.objects.create_user(username='viewer_test', password='pass12345')
    viewer_role = Role.objects.create(role_name='Solo lectura', **{m: 1 for m in MODULES})
    UserRole.objects.create(user_id=viewer, role=viewer_role)
    return admin, viewer
