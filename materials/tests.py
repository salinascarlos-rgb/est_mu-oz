from django.test import TestCase
from django.urls import reverse

from core.models import Currency, Status
from core.testing import create_users
from inventory.models import InventoryMovements, LocationInventory, MovementType
from .models import Material, Unit, MaterialType


class MaterialViewsTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.admin, cls.viewer = create_users()
        cls.unit = Unit.objects.get(symbol='KG')
        cls.mtype = MaterialType.objects.get(symbol='RM')
        cls.active = Status.objects.filter(is_active=True).first()
        cls.material = Material.objects.create(id_material='M001', name='Estuco', description='Bulto 25 kg',
                                               unit=cls.unit, material_type=cls.mtype, status=cls.active)

    def setUp(self):
        self.client.force_login(self.admin)

    def data(self, **extra):
        data = {'id_material': 'M002', 'name': 'Pegante', 'description': 'Cerámica',
                'unit': self.unit.pk, 'material_type': self.mtype.pk, 'status': self.active.pk}
        data.update(extra)
        return data

    def test_list_and_csv(self):
        self.assertContains(self.client.get(reverse('materials:materials_list')), 'Estuco')
        csv_text = self.client.get(reverse('materials:materials_list'), {'export': 'csv'}).content.decode('utf-8-sig')
        self.assertTrue(csv_text.startswith('ID material,Nombre,Descripción'))
        self.assertIn('M001', csv_text)

    def test_create_redirects_to_list_with_message(self):
        r = self.client.post(reverse('materials:material_create'), self.data(), follow=True)
        self.assertRedirects(r, reverse('materials:materials_list'))
        self.assertContains(r, 'creado correctamente')
        self.assertTrue(Material.objects.filter(id_material='M002').exists())

    def test_edit(self):
        r = self.client.post(reverse('materials:material_edit', args=[self.material.pk]),
                             self.data(id_material='M001', name='Estuco Premium'))
        self.assertRedirects(r, reverse('materials:materials_list'))
        self.material.refresh_from_db()
        self.assertEqual(self.material.name, 'Estuco Premium')

    def test_delete_unused(self):
        m = Material.objects.create(id_material='M009', name='Temporal', unit=self.unit,
                                    material_type=self.mtype, status=self.active)
        self.client.post(reverse('materials:material_delete', args=[m.pk]))
        self.assertFalse(Material.objects.filter(pk=m.pk).exists())

    def test_delete_used_material_shows_message(self):
        InventoryMovements.objects.create(
            id_inventory_movement='T1', id_location=LocationInventory.objects.create(id_location='L1', name='B', code='B1'),
            id_material=self.material, quantity=1, unit_type=self.unit, price=1,
            currency=Currency.objects.get(symbol='COP'), movement_type=MovementType.objects.get(symbol='PUR'),
            created_by=self.admin,
        )
        r = self.client.post(reverse('materials:material_delete', args=[self.material.pk]), follow=True)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'No se puede eliminar')
        self.assertTrue(Material.objects.filter(pk=self.material.pk).exists())

    def test_view_only_user(self):
        self.client.force_login(self.viewer)
        self.assertEqual(self.client.get(reverse('materials:materials_list')).status_code, 200)
        for name, args in [('materials:material_create', []), ('materials:material_edit', [self.material.pk]),
                           ('materials:material_bulk_create', [])]:
            self.assertRedirects(self.client.get(reverse(name, args=args)), reverse('materials:materials_list'))
        self.client.post(reverse('materials:material_delete', args=[self.material.pk]))
        self.assertTrue(Material.objects.filter(pk=self.material.pk).exists())

    def test_bulk_template_download(self):
        r = self.client.get(reverse('materials:download_template_materials'))
        self.assertEqual(r.status_code, 200)
        self.assertIn('id_material', r.content.decode('utf-8-sig').splitlines()[0])
