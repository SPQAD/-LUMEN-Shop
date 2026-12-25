from decimal import Decimal
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from django.db import DatabaseError
from django.db.models import Q,Count,Sum,F,DecimalField,ExpressionWrapper
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.shortcuts import render,redirect,get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.utils import timezone
from .models import Product,Category,Order,OrderItem,Activity
from .forms import RegistrationForm,QuantityForm,CheckoutForm
from .services import snapshot_cart,place_order,CheckoutError
import csv

def note(request,action,detail):
    if request.user.is_authenticated:
        Activity.objects.create(user=request.user,action=action,detail=str(detail)[:250])

def home(request):
    q=request.GET.get("q","").strip()[:100]
    category=request.GET.get("category","")
    sort=request.GET.get("sort","")
    qs=Product.objects.filter(active=True).select_related("category")
    if q:
        qs=qs.filter(Q(name__icontains=q)|Q(description__icontains=q)|Q(sku__icontains=q)|Q(category__name__icontains=q))
        note(request,"查询",q)
    if category.isdigit():qs=qs.filter(category_id=int(category))
    if sort=="price_asc":qs=qs.order_by("price","pk")
    elif sort=="price_desc":qs=qs.order_by("-price","pk")
    elif sort=="new":qs=qs.order_by("-created_at","pk")
    featured=Product.objects.filter(active=True,featured=True).select_related("category").first()
    page=Paginator(qs,12).get_page(request.GET.get("page"))
    return render(request,"shop/home.html",{"page":page,"categories":Category.objects.all(),"q":q,"category":category,"sort":sort,"featured":featured,"filtered":bool(q or category or sort)})

def detail(request,pk):
    p=get_object_or_404(Product,pk=pk,active=True)
    note(request,"浏览",p.name)
    related=Product.objects.filter(active=True,category=p.category).exclude(pk=p.pk)[:4]
    return render(request,"shop/detail.html",{"product":p,"related":related})

def register(request):
    if request.user.is_authenticated:return redirect("home")
    form=RegistrationForm(request.POST or None)
    if request.method=="POST" and form.is_valid():
        user=form.save()
        login(request,user)
        note(request,"注册",user.username)
        messages.success(request,"注册成功，欢迎来到光野。")
        return redirect("home")
    return render(request,"registration/register.html",{"form":form})

def cart_page(request):
    rows,total=snapshot_cart(request.session.get("cart",{}))
    return render(request,"shop/cart.html",{"rows":rows,"total":total,"can_checkout":bool(rows) and all(r["valid"] for r in rows)})

@require_POST
def cart_add(request,pk):
    p=get_object_or_404(Product,pk=pk,active=True)
    form=QuantityForm(request.POST)
    if not form.is_valid():messages.error(request,"请输入 1–99 的数量。");return redirect("detail",pk=pk)
    cart=request.session.get("cart",{})
    n=cart.get(str(pk),0)+form.cleaned_data["quantity"]
    if (str(pk) not in cart and len(cart)>=20) or n>min(p.stock,99):
        messages.error(request,"库存不足或超过购物袋上限。")
    else:
        cart[str(pk)]=n;request.session["cart"]=cart;request.session.pop("quote",None);messages.success(request,"已加入购物袋。")
    return redirect("cart")

@require_POST
def cart_update(request,pk):
    cart=request.session.get("cart",{})
    key=str(pk)
    if key not in cart:return redirect("cart")
    if request.POST.get("action")=="remove":
        cart.pop(key,None)
    else:
        form=QuantityForm(request.POST)
        p=Product.objects.filter(pk=pk,active=True).first()
        if not p or not form.is_valid() or form.cleaned_data["quantity"]>p.stock:
            messages.error(request,"商品已下架、数量无效或库存不足。");return redirect("cart")
        cart[key]=form.cleaned_data["quantity"]
    request.session["cart"]=cart;request.session.pop("quote",None)
    return redirect("cart")

@login_required
def checkout(request):
    cart=request.session.get("cart",{})
    rows,total=snapshot_cart(cart)
    if not rows or any(not r["valid"] for r in rows):
        messages.error(request,"请检查购物袋中的商品与库存。");return redirect("cart")
    form=CheckoutForm(request.POST or None,initial={"email":request.user.email,"recipient":request.user.first_name or request.user.username})
    if request.method=="POST" and form.is_valid():
        try:
            quote=request.session.get("quote")
            if quote is None or Decimal(quote)!=total:raise CheckoutError("价格已更新，请核对金额后重新提交。")
            order=place_order(request.user,cart,form.cleaned_data,expected_total=Decimal(quote))
        except (CheckoutError,DatabaseError) as exc:
            msg=str(exc) if isinstance(exc,CheckoutError) else "订单提交失败，未扣减库存，请稍后重试。"
            form.add_error(None,msg)
        else:
            request.session.pop("cart",None);request.session.pop("quote",None)
            messages.success(request,"模拟付款成功，订单已创建。")
            return redirect("order_detail",number=order.number)
    request.session["quote"]=str(total)
    return render(request,"shop/checkout.html",{"form":form,"rows":rows,"total":total})

@login_required
def orders(request):
    qs=request.user.orders.prefetch_related("items")
    page=Paginator(qs,15).get_page(request.GET.get("page"))
    return render(request,"shop/orders.html",{"page":page})

@login_required
def order_detail(request,number):
    order=get_object_or_404(Order.objects.prefetch_related("items"),number=number,user=request.user)
    return render(request,"shop/order_detail.html",{"order":order})

def report_data():
    orders=Order.objects.all()
    stats=orders.aggregate(count=Count("id"),revenue=Sum("total",default=0))
    stats["pending"]=orders.filter(status=Order.Status.PAID).count()
    from django.contrib.auth.models import User
    stats["customers"]=User.objects.filter(is_staff=False).count()
    # Group in database by date; use UTC for predictable SQL on MySQL without time-zone tables.
    import datetime
    days=list(orders.annotate(day=TruncDate("created_at",tzinfo=datetime.timezone.utc)).values("day").annotate(count=Count("pk"),revenue=Sum("total")).order_by("-day")[:30])
    amount=ExpressionWrapper(F("price")*F("quantity"),output_field=DecimalField(max_digits=18,decimal_places=2))
    top=list(OrderItem.objects.values("sku","product_name").annotate(qty=Sum("quantity"),revenue=Sum(amount)).order_by("-qty")[:20])
    peak=max([d["revenue"] for d in days]+[Decimal("1")])
    for d in days:d["width"]=int(d["revenue"]/peak*100)
    return stats,days,top

@staff_member_required
@permission_required("shop.view_order",raise_exception=True)
def report(request):
    stats,days,top=report_data()
    return render(request,"shop/report.html",{"stats":stats,"days":days,"top":top})

@staff_member_required
@permission_required("shop.view_order",raise_exception=True)
def report_csv(request):
    stats,days,top=report_data()
    response=HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"]='attachment; filename="lumen-sales.csv"'
    response.write("\ufeff")
    writer=csv.writer(response)
    def safe(v):
        s=str(v)
        return "'"+s if s.startswith(("=","+","-","@","\t","\r","\n")) else s
    writer.writerow(["日期（UTC）","订单数","模拟销售额（元）"])
    for d in days:writer.writerow([d["day"],d["count"],d["revenue"]])
    writer.writerow([]);writer.writerow(["商品编号","商品名称","销量","模拟销售额（元）"])
    for p in top:writer.writerow([safe(p["sku"]),safe(p["product_name"]),p["qty"],p["revenue"]])
    return response
