from django.contrib import admin,messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404,redirect,render
from django.urls import path,reverse
from django.utils.html import format_html
from django.http import HttpResponseNotAllowed
from .models import Category,Product,Order,OrderItem,MailLog,Activity
from .forms import ProductAdminForm,ShipForm
from .services import ship_order,complete_order,retry_notice,CheckoutError

admin.site.site_header="LUMEN 光野 · 商家管理中心"
admin.site.site_title="LUMEN 商家后台"
admin.site.index_title="运营与销售管理"

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display=("name","sort")
    list_editable=("sort",)
    search_fields=("name",)

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    form=ProductAdminForm
    list_display=("thumbnail","sku","name","category","price","stock","active","featured")
    list_editable=("price","stock","active","featured")
    list_display_links=("thumbnail","name")
    list_filter=("category","active","featured")
    search_fields=("name","sku","description")
    readonly_fields=("thumbnail","created_at","updated_at")
    fieldsets=((None,{"fields":("name","sku","category","description")}),("价格与库存",{"fields":("price","stock","active","featured")}),("商品图片",{"fields":("image","thumbnail")}),("记录",{"fields":("created_at","updated_at")}))
    @admin.display(description="图片")
    def thumbnail(self,obj):
        if obj.image:return format_html('<img src="{}" width="72" height="72" style="object-fit:cover;border-radius:6px">',obj.image.url)
        return "无图片"

class ItemInline(admin.TabularInline):
    model=OrderItem
    extra=0
    can_delete=False
    fields=("product_name","sku","price","quantity","subtotal")
    readonly_fields=fields
    def has_add_permission(self,request,obj=None):return False

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display=("number","user","total","status","tracking","created_at")
    list_filter=("status","created_at")
    search_fields=("number","user__username","recipient","tracking","email")
    list_select_related=("user",)
    readonly_fields=("number","user","recipient","phone","address","email","total","status","tracking","created_at","shipped_at","completed_at")
    inlines=[ItemInline]
    change_form_template="admin/shop/order/change_form.html"
    def has_add_permission(self,request):return False
    def has_delete_permission(self,request,obj=None):return False
    def get_urls(self):
        return [
            path("<int:order_id>/ship/",self.admin_site.admin_view(self.ship_view),name="shop_order_ship"),
            path("<int:order_id>/retry/",self.admin_site.admin_view(self.retry_view),name="shop_order_retry"),
            path("<int:order_id>/complete/",self.admin_site.admin_view(self.complete_view),name="shop_order_complete"),
        ]+super().get_urls()
    def get_order(self,request,order_id):
        order=get_object_or_404(Order,pk=order_id)
        if not self.has_change_permission(request,order):raise PermissionDenied
        return order
    def ship_view(self,request,order_id):
        order=self.get_order(request,order_id)
        form=ShipForm(request.POST or None)
        if request.method=="POST" and form.is_valid():
            try:status=ship_order(order.pk,form.cleaned_data["tracking"])
            except CheckoutError as exc:form.add_error(None,str(exc))
            else:
                label=dict(MailLog.Status.choices)[status]
                self.message_user(request,f"订单已发货，邮件状态：{label}",messages.SUCCESS if status==MailLog.Status.SENT else messages.WARNING)
                return redirect("admin:shop_order_change",order.pk)
        return render(request,"admin/shop/order/ship.html",{**self.admin_site.each_context(request),"order":order,"form":form,"title":"订单发货"})
    def retry_view(self,request,order_id):
        order=self.get_order(request,order_id)
        if request.method!="POST":return HttpResponseNotAllowed(["POST"])
        try:status=retry_notice(order.pk);self.message_user(request,"邮件状态："+dict(MailLog.Status.choices)[status])
        except CheckoutError as exc:self.message_user(request,str(exc),messages.ERROR)
        return redirect("admin:shop_order_change",order.pk)
    def complete_view(self,request,order_id):
        order=self.get_order(request,order_id)
        if request.method!="POST":return HttpResponseNotAllowed(["POST"])
        try:complete_order(order.pk);self.message_user(request,"订单已完成。")
        except CheckoutError as exc:self.message_user(request,str(exc),messages.ERROR)
        return redirect("admin:shop_order_change",order.pk)

class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self,request):return False
    def has_change_permission(self,request,obj=None):return False
    def has_delete_permission(self,request,obj=None):return False

@admin.register(MailLog)
class MailLogAdmin(ReadOnlyAdmin):
    list_display=("order","recipient","subject","status","created_at")
    list_filter=("status","created_at")
    search_fields=("recipient","subject","order__tracking")
    readonly_fields=("order","recipient","subject","body","status","error","created_at","sent_at")

@admin.register(Activity)
class ActivityAdmin(ReadOnlyAdmin):
    list_display=("user","action","detail","created_at")
    list_filter=("action","created_at")
    search_fields=("user__username","detail")
    readonly_fields=("user","action","detail","created_at")
