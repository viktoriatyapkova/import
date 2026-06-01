from django import forms

from .models import Order, Product, Supplier


class ProductForm(forms.ModelForm):
    supplier_name = forms.CharField(label="Поставщик", required=True)

    class Meta:
        model = Product
        fields = [
            "article",
            "name",
            "unit",
            "price",
            "discount",
            "quantity",
            "description",
            "photo",
            "category",
            "manufacturer",
        ]

        labels = {
            "article": "Артикул",
            "name": "Наименование",
            "unit": "Единица измерения",
            "price": "Цена",
            "discount": "Скидка",
            "quantity": "Количество на складе",
            "description": "Описание товара",
            "photo": "Фото",
            "category": "Категория",
            "manufacturer": "Производитель",
        }

        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        categories = (
            Product.objects
            .exclude(category__isnull=True)
            .exclude(category="")
            .values_list("category", flat=True)
            .distinct()
        )

        manufacturers = (
            Product.objects
            .exclude(manufacturer__isnull=True)
            .exclude(manufacturer="")
            .values_list("manufacturer", flat=True)
            .distinct()
        )

        self.fields["category"].widget = forms.Select(
            choices=[("", "Выберите категорию")] + [(c, c) for c in categories]
        )

        self.fields["manufacturer"].widget = forms.Select(
            choices=[("", "Выберите производителя")] + [(m, m) for m in manufacturers]
        )

        if self.instance.pk and self.instance.supplier:
            self.fields["supplier_name"].initial = self.instance.supplier.name

    def save(self, commit=True):
        supplier, _ = Supplier.objects.get_or_create(
            name=self.cleaned_data["supplier_name"].strip()
        )

        instance = super().save(commit=False)
        instance.supplier = supplier

        if commit:
            instance.save()

        return instance

    def clean_price(self):
        price = self.cleaned_data.get("price")

        if price is not None and price < 0:
            raise forms.ValidationError("Цена не может быть отрицательной")

        return price

    def clean_quantity(self):
        quantity = self.cleaned_data.get("quantity")

        if quantity is not None and quantity < 0:
            raise forms.ValidationError("Количество не может быть отрицательным")

        return quantity


class OrderForm(forms.ModelForm):
    STATUS_CHOICES = [
        ("Новый", "Новый"),
        ("В обработке", "В обработке"),
        ("Готов к выдаче", "Готов к выдаче"),
        ("Выдан", "Выдан"),
        ("Отменён", "Отменён"),
    ]

    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        label="Статус заказа"
    )

    class Meta:
        model = Order
        fields = [
            "article",
            "status",
            "pickup_point",
            "create_date",
            "delivery_date",
            "client_name",
            "pickup_code",
        ]

        labels = {
            "article": "Артикул заказа",
            "status": "Статус заказа",
            "pickup_point": "Адрес пункта выдачи",
            "create_date": "Дата заказа",
            "delivery_date": "Дата доставки",
            "client_name": "ФИО клиента",
            "pickup_code": "Код получения",
        }

        widgets = {
            "create_date": forms.DateTimeInput(
                attrs={"type": "datetime-local"},
                format="%Y-%m-%dT%H:%M",
            ),
            "delivery_date": forms.DateTimeInput(
                attrs={"type": "datetime-local"},
                format="%Y-%m-%dT%H:%M",
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance and self.instance.pk:
            if self.instance.create_date:
                self.initial["create_date"] = self.instance.create_date.strftime(
                    "%Y-%m-%dT%H:%M"
                )

            if self.instance.delivery_date:
                self.initial["delivery_date"] = self.instance.delivery_date.strftime(
                    "%Y-%m-%dT%H:%M"
                )