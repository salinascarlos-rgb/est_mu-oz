from django.db.models import ProtectedError
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Material, Unit, MaterialType
from core.models import Status
from .forms import MaterialForm, CsvUploadForm
from django.core.paginator import Paginator
from django.http import HttpResponse
import csv
import re
import io
from django.db import models
from users.models import UserRole
from django.contrib import messages

# Create your views here.
@login_required
def materials_list(request):

    max_permission = UserRole.objects.filter(user_id=request.user).aggregate(max_permission=models.Max('role__materials'))['max_permission'] or 0

    if max_permission == 0:
        return redirect('dashboard')
    
    materials_list = Material.objects.all().order_by('id_material')

    id_material = request.GET.get('id_material')
    name = request.GET.get('name')
    material_type = request.GET.get('material_type')
    status = request.GET.get('status')

    if id_material:
        materials_list = materials_list.filter(id_material__icontains=id_material)
    if name:
        materials_list = materials_list.filter(name__icontains=name)
    if material_type:
        try:
            material_type_obj = MaterialType.objects.get(name__iexact=material_type)
            materials_list = materials_list.filter(material_type=material_type_obj)
        except MaterialType.DoesNotExist:
            materials_list = materials_list.none()
    if status:
        try:
            status_obj = Status.objects.get(name__iexact=status)
            materials_list = materials_list.filter(status=status_obj)
        except Status.DoesNotExist:
            materials_list = materials_list.none()

    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="materials.csv"'

        response.write('\ufeff'.encode('utf-8'))
        writer = csv.writer(response)

        writer.writerow(['ID material','Nombre','Descripción','Unidad','Tipo','Estado','Creado por','Creado el','Actualizado el'])

        for material in materials_list:
            writer.writerow([
                material.id_material,
                material.name,
                material.description,
                material.unit,
                material.material_type,
                material.status,
                material.created_by.username if material.created_by else 'N/A',
                material.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                material.updated_at.strftime('%Y-%m-%d %H:%M:%S'),
            ])
        return response

    paginator = Paginator(materials_list,10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    try:
        all_statuses = Status.objects.all().order_by('name')
    except NameError:
        all_statuses = []

    try:
        all_material_types = MaterialType.objects.all().order_by('name')
    except NameError:
        all_material_types = []

    context = {
        'page_obj': page_obj,
        'all_statuses': all_statuses,
        'all_material_types': all_material_types,
    }


    return render(request, 'materials/materials_list.html', context)

@login_required
def material_create(request):

    max_permission = UserRole.objects.filter(user_id=request.user).aggregate(max_permission=models.Max('role__materials'))['max_permission'] or 0

    if max_permission == 1:
        return redirect('materials:materials_list')
    if max_permission == 0:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = MaterialForm(request.POST)
        if form.is_valid():

            material = form.save(commit=False)
            material.created_by = request.user
            material.save()
            messages.success(request, f"Material {material} creado correctamente.")
            return redirect('materials:materials_list')
    else:
        form = MaterialForm()

    return render(request, 'materials/material_form.html',{'form':form})

@login_required
def material_edit(request,pk):

    material = get_object_or_404(Material,pk=pk)

    max_permission = UserRole.objects.filter(user_id=request.user).aggregate(max_permission=models.Max('role__materials'))['max_permission'] or 0

    if max_permission == 1:
        return redirect('materials:materials_list')
    if max_permission == 0:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = MaterialForm(request.POST, instance=material)
        if form.is_valid():
            form.save()
            messages.success(request, f"Material {material} actualizado correctamente.")
            return redirect('materials:materials_list')
    else:
        form = MaterialForm(instance=material)

    context = {
        'form': form,
        'material': material,
    }

    return render(request, 'materials/material_form.html', context)

@login_required
def material_delete(request,pk):

    max_permission = UserRole.objects.filter(user_id=request.user).aggregate(max_permission=models.Max('role__materials'))['max_permission'] or 0

    if max_permission < 2:
        return redirect('materials:materials_list')
    
    material = get_object_or_404(Material,pk=pk)

    if request.method == 'POST':
        try:
            material.delete()
            messages.success(request, f"Material {material} eliminado.")
        except ProtectedError:
            messages.error(
                request,
                f"No se puede eliminar {material} porque ya se usa en otros registros "
                f"(compras, ventas o movimientos). Puede marcarlo como inactivo."
            )
        return redirect('materials:materials_list')
    
    return redirect('materials:materials_list')

@login_required
def material_bulk_create(request):

    max_permission = UserRole.objects.filter(user_id=request.user).aggregate(max_permission=models.Max('role__materials'))['max_permission'] or 0

    if max_permission < 2:
        return redirect('materials:materials_list')
    
    if request.method == 'POST':
        form = CsvUploadForm(request.POST,request.FILES)

        if form.is_valid():
            csv_file = request.FILES['csv_file']

            status_map = {
                status.name.strip().lower(): status
                for status in Status.objects.all()
            }
            # Se aceptan también los nombres en inglés de archivos CSV anteriores
            for status in Status.objects.all():
                for alias in (['active', 'activo'] if status.is_active else ['inactive', 'inactivo']):
                    status_map.setdefault(alias, status)

            unit_map = {
                unit.symbol.strip().lower(): unit
                for unit in Unit.objects.all()
            }
            unit_map.update({unit.name.strip().lower(): unit
                for unit in Unit.objects.all()
            })

            material_type_map = {
                material_type.symbol.strip().lower(): material_type
                for material_type in MaterialType.objects.all()
            }
            material_type_map.update({material_type.name.strip().lower(): material_type
                for material_type in MaterialType.objects.all()
            })

            try:
                data_set = csv_file.read().decode('UTF-8')
            except UnicodeDecodeError:
                try:
                    csv_file.seek(0)
                    data_set = csv_file.read().decode('ISO-8859-1')
                except Exception as e:
                    return render(request, 'materials/material_bulk_upload.html',{'form':form})
                
            io_string = io.StringIO(data_set)
            reader = csv.DictReader(io_string)

            if reader.fieldnames:
                if reader.fieldnames[0].startswith('\ufeff'):
                    reader.fieldnames[0] = reader.fieldnames[0].lstrip('/ufeff')

                cleaned_fieldnames = [key.strip().lower() for key in reader.fieldnames]
                reader.fieldnames = cleaned_fieldnames

            successful_records = []
            error_records = []
            materials_to_create = []

            for i, row in enumerate(reader):

                row_number = i + 2
                form_data = {}

                for key,value in row.items():
                    cleaned_value = value.strip() if isinstance(value,str) else value
                    form_data[key] = cleaned_value

                unit_value = form_data.get('unit','').strip().lower()
                unit_obj = unit_map.get(unit_value)

                if unit_obj:
                    form_data['unit'] = unit_obj.pk
                else:
                    error_records.append({
                        'row':row_number,
                        'data': row,
                        'errors':{'unit':f'La unidad "{unit_value}" no existe o no es válida.'}
                    })
                    continue

                material_type_value = form_data.get('material_type','').strip().lower()
                material_type_obj = material_type_map.get(material_type_value)

                if material_type_obj:
                    form_data['material_type'] = material_type_obj.pk
                else:
                    error_records.append({
                        'row':row_number,
                        'data': row,
                        'errors':{'material_type':f'El tipo de material "{material_type_value}" no existe o no es válido.'}
                    })
                    continue

                status_value = form_data.get('status','').strip().lower()
                status_obj = status_map.get(status_value)

                if status_obj:
                    form_data['status'] = status_obj.pk
                else:
                    error_records.append({
                        'row':row_number,
                        'data': row,
                        'errors':{'status':f'El estado "{status_value}" no existe o no es válido.'}
                    })
                    continue

                form = MaterialForm(form_data)

                if form.is_valid():
                    material = form.save(commit=False)
                    material.created_by = request.user
                    materials_to_create.append(material)
                    successful_records.append({'row':row_number, 'data':form_data})
                else:
                    errors = {
                        field:', '.join(err)
                        for field, err in form.errors.items()
                    }
                    error_records.append({
                        'row': row_number,
                        'data': form_data,
                        'errors': errors
                    })
            
            if materials_to_create:
                Material.objects.bulk_create(materials_to_create)

            messages.success(request, f'Proceso terminado. Se crearon {len(successful_records)} materiales.')

            context = {
                'form': form,
                'successful_count': len(successful_records),
                'error_count': len(error_records),
                'total_rows': len(successful_records) + len(error_records),
                'error_records': error_records,
                'successful_records': successful_records,
                'report_generated': True
            }

            return render(request, 'materials/material_bulk_upload.html', context)
        
        return render(request, 'materials/material_bulk_upload.html', {'form':form})
    
    else:

        form = CsvUploadForm()
        return render(request, 'materials/material_bulk_upload.html', {'form':form})
    

@login_required
def download_template_materials(request):

    header_fields = ['id_material', 'name', 'description', 'unit', 'material_type', 'status']
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="material_template.csv"'

    writer = csv.writer(response)
    writer.writerow(header_fields)

    return response