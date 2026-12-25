from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from shop import views
urlpatterns=[
    path("admin/sales/",views.report,name="sales_report"),
    path("admin/sales/csv/",views.report_csv,name="sales_csv"),
    path("admin/",admin.site.urls),
    path("",views.home,name="home"),
    path("products/<int:pk>/",views.detail,name="detail"),
    path("register/",views.register,name="register"),
    path("login/",auth_views.LoginView.as_view(template_name="registration/login.html"),name="login"),
    path("logout/",auth_views.LogoutView.as_view(),name="logout"),
    path("password/change/",auth_views.PasswordChangeView.as_view(template_name="registration/password.html"),name="password_change"),
    path("password/changed/",auth_views.PasswordChangeDoneView.as_view(template_name="registration/password_done.html"),name="password_change_done"),
    path("cart/",views.cart_page,name="cart"),
    path("cart/add/<int:pk>/",views.cart_add,name="cart_add"),
    path("cart/update/<int:pk>/",views.cart_update,name="cart_update"),
    path("checkout/",views.checkout,name="checkout"),
    path("orders/",views.orders,name="orders"),
    path("orders/<uuid:number>/",views.order_detail,name="order_detail"),
]
if settings.DEBUG: urlpatterns += static(settings.MEDIA_URL,document_root=settings.MEDIA_ROOT)
