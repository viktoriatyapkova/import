from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.db.models import Q
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .forms import OrderForm, ProductForm
from .models import Order, OrderItem, Product, Supplier


class UserLoginView(LoginView):
    template_name = "core/login.html"
    redirect_authenticated_user = True


class ProductListView(ListView):
    model = Product
    template_name = "core/product_list.html"
    context_object_name = "products"

    def get_queryset(self):
        queryset = Product.objects.select_related("supplier").all()

        search = self.request.GET.get("search")
        supplier = self.request.GET.get("supplier")
        sort = self.request.GET.get("sort")

        if search:
            queryset = queryset.filter(
                Q(article__icontains=search)
                | Q(name__icontains=search)
                | Q(description__icontains=search)
                | Q(manufacturer__icontains=search)
                | Q(category__icontains=search)
            )

        if supplier and supplier != "all":
            queryset = queryset.filter(supplier_id=supplier)

        if sort == "asc":
            queryset = queryset.order_by("quantity")
        elif sort == "desc":
            queryset = queryset.order_by("-quantity")

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        user = self.request.user

        can_use_filters = (
            user.is_authenticated
            and user.role
            and user.role.name in ["admin", "manager"]
        )

        is_admin = (
            user.is_authenticated
            and user.role
            and user.role.name == "admin"
        )

        context["suppliers"] = Supplier.objects.all()
        context["search"] = self.request.GET.get("search", "")
        context["selected_supplier"] = self.request.GET.get("supplier", "all")
        context["sort"] = self.request.GET.get("sort", "")
        context["can_use_filters"] = can_use_filters
        context["is_admin"] = is_admin

        return context


class AdminRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        user = self.request.user

        return (
            user.is_authenticated
            and user.role
            and user.role.name == "admin"
        )

    def handle_no_permission(self):
        messages.error(self.request, "У вас нет прав для выполнения этого действия")
        return redirect("product_list")


class ProductCreateUpdateMixin:
    model = Product
    form_class = ProductForm
    template_name = "core/product_form.html"
    success_url = reverse_lazy("product_list")


class ProductCreateView(AdminRequiredMixin, ProductCreateUpdateMixin, CreateView):
    def form_valid(self, form):
        messages.success(self.request, "Товар успешно добавлен")
        return super().form_valid(form)


class ProductUpdateView(AdminRequiredMixin, ProductCreateUpdateMixin, UpdateView):
    def form_valid(self, form):
        messages.success(self.request, "Товар успешно обновлён")
        return super().form_valid(form)


class ProductDeleteView(AdminRequiredMixin, DeleteView):
    model = Product
    template_name = "core/product_confirm_delete.html"
    success_url = reverse_lazy("product_list")

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()

        if OrderItem.objects.filter(product=self.object).exists():
            messages.error(
                request,
                "Нельзя удалить товар, который присутствует в заказе"
            )
            return redirect("product_list")

        messages.success(request, "Товар успешно удалён")
        return super().post(request, *args, **kwargs)


class ManagerOrAdminRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        user = self.request.user

        return (
            user.is_authenticated
            and user.role
            and user.role.name in ["admin", "manager"]
        )

    def handle_no_permission(self):
        messages.error(self.request, "У вас нет прав для просмотра заказов")
        return redirect("product_list")


class OrderListView(ManagerOrAdminRequiredMixin, ListView):
    model = Order
    template_name = "core/order_list.html"
    context_object_name = "orders"

    def get_queryset(self):
        return (
            Order.objects
            .select_related("pickup_point", "user")
            .prefetch_related("items__product")
            .order_by("-create_date")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        user = self.request.user

        context["is_admin"] = (
            user.is_authenticated
            and user.role
            and user.role.name == "admin"
        )

        return context


class OrderCreateView(AdminRequiredMixin, CreateView):
    model = Order
    form_class = OrderForm
    template_name = "core/order_form.html"
    success_url = reverse_lazy("order_list")

    def form_valid(self, form):
        messages.success(self.request, "Заказ успешно добавлен")
        return super().form_valid(form)


class OrderUpdateView(AdminRequiredMixin, UpdateView):
    model = Order
    form_class = OrderForm
    template_name = "core/order_form.html"
    success_url = reverse_lazy("order_list")

    def form_valid(self, form):
        messages.success(self.request, "Заказ успешно обновлён")
        return super().form_valid(form)


class OrderDeleteView(AdminRequiredMixin, DeleteView):
    model = Order
    template_name = "core/order_confirm_delete.html"
    success_url = reverse_lazy("order_list")

    def form_valid(self, form):
        messages.success(self.request, "Заказ успешно удалён")
        return super().form_valid(form)


def logout_view(request):
    logout(request)
    return redirect("login")