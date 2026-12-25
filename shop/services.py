"""Business logic shared by storefront and admin. Orders lock rows before deduction."""
from django.db import transaction
from django.db.models import F
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from decimal import Decimal
from .models import Product,Order,OrderItem,MailLog,Activity

class CheckoutError(Exception):pass

def snapshot_cart(raw):
    valid={int(k):v for k,v in raw.items() if str(k).isdigit() and isinstance(v,int) and 0<v<=99}
    pmap={p.pk:p for p in Product.objects.filter(pk__in=valid).select_related("category")}
    rows=[]
    for pid,qty in valid.items():
        p=pmap.get(pid)
        if p:rows.append({"product":p,"quantity":qty,"subtotal":p.price*qty,"valid":p.active and p.stock>=qty})
        else:rows.append({"product":None,"id":pid,"quantity":qty,"subtotal":Decimal("0"),"valid":False})
    return rows,sum((r["subtotal"] for r in rows),Decimal("0.00"))

@transaction.atomic
def place_order(user,raw,details,expected_total=None):
    if not raw or len(raw)>20:raise CheckoutError("购物袋为空或商品种类超过 20 种。")
    try:
        quantities={int(k):v for k,v in raw.items()}
    except (ValueError,TypeError):raise CheckoutError("购物袋数据异常。")
    if any(not isinstance(v,int) or v<1 or v>99 for v in quantities.values()):raise CheckoutError("购买数量无效。")
    products=list(Product.objects.select_for_update().filter(pk__in=quantities).order_by("pk"))
    if len(products)!=len(quantities):raise CheckoutError("部分商品已经删除，请重新查看购物袋。")
    total=Decimal("0.00")
    for p in products:
        qty=quantities[p.pk]
        if not p.active or p.stock<qty:raise CheckoutError(f"{p.name} 已下架或库存不足。")
        total+=p.price*qty
    if expected_total is not None and total!=expected_total:raise CheckoutError("价格刚刚变化，请核对后重新结算。")
    order=Order.objects.create(user=user,total=total,**{k:details[k] for k in ("recipient","phone","address","email")})
    items=[]
    for p in products:
        qty=quantities[p.pk]
        updated=Product.objects.filter(pk=p.pk,stock__gte=qty,active=True).update(stock=F("stock")-qty)
        if updated!=1:raise CheckoutError("库存已变化，请重试。")
        items.append(OrderItem(order=order,product=p,product_name=p.name,sku=p.sku,price=p.price,quantity=qty))
    OrderItem.objects.bulk_create(items)
    Activity.objects.create(user=user,action="购买",detail=str(order.number))
    return order

def make_mail(order):
    return MailLog.objects.create(order=order,recipient=order.email,subject=f"LUMEN 光野 · 订单 {str(order.number)[:8].upper()} 已发货",body=f"{order.recipient}，您好！\n您的订单 {order.number} 已发货。\n物流单号：{order.tracking}\n感谢您选择 LUMEN 光野。")

def deliver_mail(log_id):
    # SMTP failures are recorded, never reported as sent. An administrator can retry.
    log=MailLog.objects.get(pk=log_id)
    if log.status!=MailLog.Status.PENDING:return log.status
    try:
        count=send_mail(log.subject,log.body,settings.DEFAULT_FROM_EMAIL,[log.recipient],fail_silently=False)
        if count!=1:raise RuntimeError("mail backend returned no sent message")
        log.status=MailLog.Status.SENT if settings.MAIL_MODE=="smtp" else MailLog.Status.DEMO
        log.sent_at=timezone.now() if log.status==MailLog.Status.SENT else None
    except Exception as exc:
        log.status=MailLog.Status.FAILED
        log.error=type(exc).__name__  # Do not leak SMTP credentials or personal data.
    log.save(update_fields=["status","sent_at","error"])
    return log.status

def ship_order(order_id,tracking):
    tracking=tracking.strip()
    if not tracking:raise CheckoutError("必须填写物流单号。")
    with transaction.atomic():
        order=Order.objects.select_for_update().get(pk=order_id)
        if order.status!=Order.Status.PAID:raise CheckoutError("仅待发货订单可执行发货。")
        order.status=Order.Status.SHIPPED
        order.tracking=tracking
        order.shipped_at=timezone.now()
        order.save(update_fields=["status","tracking","shipped_at"])
        log=make_mail(order)
    # Order and mail records have committed before sending.
    return deliver_mail(log.pk)

def retry_notice(order_id):
    with transaction.atomic():
        order=Order.objects.select_for_update().get(pk=order_id)
        if order.status not in (Order.Status.SHIPPED,Order.Status.COMPLETED):raise CheckoutError("尚未发货。")
        log=make_mail(order)
    return deliver_mail(log.pk)

@transaction.atomic
def complete_order(order_id):
    order=Order.objects.select_for_update().get(pk=order_id)
    if order.status!=Order.Status.SHIPPED:raise CheckoutError("仅已发货订单可完成。")
    order.status=Order.Status.COMPLETED
    order.completed_at=timezone.now()
    order.save(update_fields=["status","completed_at"])
