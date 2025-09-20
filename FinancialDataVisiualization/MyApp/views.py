from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import FinancialRecord, User
import openpyxl
from decimal import Decimal
from django.shortcuts import render
from decimal import Decimal, InvalidOperation

@csrf_exempt
def upload_file_by_name(request, user_name, year):
    if request.method == 'POST':
        file = request.FILES.get('file')        
        
        if not file or not user_name:
            return JsonResponse({'error': 'Missing file or name'}, status=400)

        user, _ = User.objects.get_or_create(name=user_name)

        try:
            wb = openpyxl.load_workbook(file)
            sheet = wb.active
        except Exception as e:
            return JsonResponse({'error': f'Error reading Excel file: {str(e)}'}, status=500)

        count_new, count_updated = 0, 0
        for i, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
            try:
                month, amount = row

                if not month:
                    continue  # skip if month is missing

                if amount is None or amount == '':
                    amount = Decimal('0.00')  # or skip the row if preferred
                else:
                    amount = Decimal(str(amount))

                obj, created_rec = FinancialRecord.objects.update_or_create(
                    user=user,
                    year=year,
                    month=month,
                    defaults={'amount': amount}
                )
                if created_rec:
                    count_new += 1
                else:
                    count_updated += 1
            except (ValueError, TypeError, InvalidOperation) as e:
                print(f"Skipping row {i}: {row} - Error: {e}")
                continue

        return JsonResponse({'message': f'{count_new} new, {count_updated} updated'})
    
    return JsonResponse({'error': 'Invalid method'}, status=405)



def get_finances_by_name(request, user_name, year):
    try:
        user, created = User.objects.get_or_create(name=user_name)
    except User.DoesNotExist:
        return JsonResponse([], safe=False)  # or an error

    records = FinancialRecord.objects.filter(user=user, year=year).values('month','amount')
    return JsonResponse(list(records), safe=False)

def dashboard(request):
    return render(request, 'Index.html')
