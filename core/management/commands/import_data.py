import csv
import os
from typing import Any

from django.core.management.base import BaseCommand

from core.models import Order, OrderItem, PickupPoint, Product, Role, Supplier, User


class Command(BaseCommand):
    def handle(self, *args: Any, **options: Any) -> str | None:
        base_path = "import/"

        # 1. Пункты выдачи
        pp_path = os.path.join(base_path, "pp.csv")

        with open(pp_path, encoding="utf-8-sig") as f:
            for line in f:
                address = line.strip()

                if not address:
                    continue

                if address.lower() in ["address", "адрес пункта выдачи"]:
                    continue

                PickupPoint.objects.get_or_create(address=address)

        self.stdout.write(self.style.SUCCESS("Пункты выдачи импортированы"))

        # 2. Товары и поставщики
        products_path = os.path.join(base_path, "products.csv")

        with open(products_path, encoding="utf-8-sig") as f:
            reader = csv.DictReader(f, delimiter=";")

            for row in reader:
                if not row.get("article"):
                    continue

                supplier_name = row.get("supplier", "").strip() or "Не указан"

                supplier, _ = Supplier.objects.get_or_create(name=supplier_name)

                photo = row.get("photo", "").strip()

                if photo and not photo.startswith("products/"):
                    photo = f"products/{photo}"

                Product.objects.update_or_create(
                    article=row["article"].strip(),
                    defaults={
                        "name": row.get("name", "").strip(),
                        "unit": row.get("unit", "").strip(),
                        "price": row.get("price") or 0,
                        "supplier": supplier,
                        "manufacturer": row.get("manufacturer", "").strip(),
                        "category": row.get("category", "").strip(),
                        "discount": row.get("discount") or 0,
                        "quantity": row.get("quantity") or 0,
                        "description": row.get("description", "").strip(),
                        "photo": photo,
                    },
                )

        self.stdout.write(self.style.SUCCESS("Товары импортированы"))

        # 3. Пользователи и роли
        users_path = os.path.join(base_path, "users.csv")

        with open(users_path, encoding="utf-8-sig") as f:
            reader = csv.DictReader(f, delimiter=";")

            for row in reader:
                if not row.get("login"):
                    continue

                role_name = row.get("role", "").strip() or "client"

                role, _ = Role.objects.get_or_create(name=role_name)

                user, created = User.objects.get_or_create(
                    username=row["login"].strip(),
                    defaults={
                        "full_name": row.get("full_name", "").strip(),
                        "role": role,
                    },
                )

                user.full_name = row.get("full_name", "").strip()
                user.role = role

                if created:
                    user.set_password(str(row.get("password", "12345")).strip())

                user.save()

        self.stdout.write(self.style.SUCCESS("Пользователи импортированы"))

        # 4. Заказы и состав заказов
        orders_path = os.path.join(base_path, "orders.csv")

        with open(orders_path, encoding="utf-8-sig") as f:
            reader = csv.DictReader(f, delimiter=";")

            for row in reader:
                if not row.get("id"):
                    continue

                pp_value = row.get("pp", "").strip()

                if pp_value.isdigit():
                    pickup_point = PickupPoint.objects.filter(id=pp_value).first()
                else:
                    pickup_point = PickupPoint.objects.filter(address=pp_value).first()

                if pickup_point is None:
                    pickup_point = PickupPoint.objects.first()

                create_date = (
                    row.get("create_date")
                    or row.get("Дата заказа")
                )

                delivery_date = (
                    row.get("delivery_date")

                )

                if not create_date:
                    print(f"Пропущен заказ {row.get('id')}: нет даты заказа")
                    continue

                if not delivery_date:
                    print(f"Пропущен заказ {row.get('id')}: нет даты доставки")
                    continue

                order, created = Order.objects.get_or_create(
                    id=row["id"],
                    defaults={
                        "article": row.get("article", "").strip() or f"ORD-{row['id']}",
                        "create_date": create_date,
                        "delivery_date": delivery_date,
                        "client_name": row.get("client_name", "").strip(),
                        "pickup_code": row.get("pickup_code") or 0,
                        "status": row.get("status", "Новый").strip(),
                        "pickup_point": pickup_point,
                    },
                )

                if not created:
                    order.article = row.get("article", "").strip() or order.article
                    order.create_date = create_date
                    order.delivery_date = delivery_date
                    order.client_name = row.get("client_name", "").strip()
                    order.pickup_code = row.get("pickup_code") or 0
                    order.status = row.get("status", "Новый").strip()
                    order.pickup_point = pickup_point
                    order.save()

                    OrderItem.objects.filter(order=order).delete()

                items = row.get("items", "")

                if items:
                    items_list = items.split(",")

                    for i in range(0, len(items_list), 2):
                        try:
                            article = items_list[i].strip()
                            count = int(items_list[i + 1].strip())

                            product = Product.objects.get(article=article)

                            OrderItem.objects.create(
                                order=order,
                                product=product,
                                count=count,
                            )

                        except Exception as error:
                            print(f"Ошибка позиции заказа: {error}")
                            continue

        self.stdout.write(self.style.SUCCESS("Заказы импортированы"))
        self.stdout.write(self.style.SUCCESS("Импорт данных завершён"))