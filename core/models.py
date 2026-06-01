from django.contrib.auth.models import AbstractUser
from django.db import models

class Role(models.Model):
    name = models.CharField(max_length=20, unique=True, verbose_name="Роль")

    def __str__(self):
        return self.name
    
class User(AbstractUser):
    role = models.ForeignKey(Role, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Роль")
    full_name = models.CharField(max_length=255, blank=True, verbose_name="ФИО")

    def __str__(self):
        return self.full_name or self.username
    
class Supplier(models.Model):
    name = models.CharField(max_length=255, unique=True, null=False, blank=False, verbose_name="Поставщик")

    def __str__(self):
        return self.name
    
class Product(models.Model):
    article	= models.CharField(max_length=50, unique=True, null=False, blank=False, verbose_name="Артикул")
    name = models.CharField(max_length=255, verbose_name="Название")
    unit = models.CharField(max_length=20, verbose_name="Единица измерения")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Единица измерения")
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, verbose_name="Поставщик")
    manufacturer = models.CharField(max_length=255, blank=True, verbose_name="Производитель")
    category = models.CharField(max_length=255, blank=True, verbose_name="Категория")
    discount = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name="Скидка")
    quantity = models.IntegerField(default=0, verbose_name="Количество")
    description = models.TextField(verbose_name="Описание")
    photo = models.ImageField(upload_to="products/", null=True, blank=True, verbose_name="Фото")

    def save(self, *args, **kwargs):
        try:
            this = Product.objects.get(id=self.id)
            if this.photo and self.photo and this.photo != self.photo:
                this.photo.delete(save=False)
        except Exception:
            pass
        super().save(*args, **kwargs)

        
    @property
    def final_price(self):
        return self.price * (1 - self.discount / 100) if self.discount else self.price
    
    def __str__(self):
        return self.name
    
class PickupPoint(models.Model):
    address = models.TextField(verbose_name="Адрес пункта выдачи")

    def __str__(self):
        return self.address
    
class Order(models.Model):
    article	= models.CharField(max_length=200, unique=True, blank=False, verbose_name="Артикул")	
    create_date	= models.DateTimeField(verbose_name="Дата создания заказа")
    delivery_date = models.DateTimeField(verbose_name="Дата доставки")
    pickup_point = models.ForeignKey(PickupPoint, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Пункт выдачи")
    client_name = models.CharField(max_length=255, null=True, blank=True, verbose_name="ФИО клиента")	
    pickup_code	= models.IntegerField(verbose_name="Код получения")
    status = models.CharField(max_length=50, default="Новый", verbose_name="Статус")
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,  verbose_name="Пользователь")

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        if not self.article:
            self.article = f'ORD-{self.id}'
            super().save(update_fields=["article"])

    def __str__(self):
        return self.article
    
class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name="items", on_delete=models.CASCADE, verbose_name="Заказ")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="Товар")
    count = models.IntegerField(verbose_name="Количество")

    def __str__(self):
        return f'{self.order} - {self.product} * {self.count}'
    




