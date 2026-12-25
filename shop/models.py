import uuid
from pathlib import Path
from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal

def product_image_path(instance, filename):
    return "products/" + uuid.uuid4().hex + Path(filename).suffix.lower()

class Category(models.Model):
    name = models.CharField("分类名称",max_length=60,unique=True)
    sort = models.PositiveIntegerField("排序",default=0)
    class Meta:
        ordering = ["sort","name"]
        verbose_name = "商品分类"
        verbose_name_plural = verbose_name
    def __str__(self):return self.name

class Product(models.Model):
    name = models.CharField("商品名称",max_length=150)
    category = models.ForeignKey(Category,on_delete=models.PROTECT,related_name="products",verbose_name="商品分类")
    sku = models.CharField("商品编号",max_length=48,unique=True)
    description = models.TextField("商品介绍",max_length=3000)
    price = models.DecimalField("售价（元）",max_digits=10,decimal_places=2,validators=[MinValueValidator(Decimal("0.01"))])
    stock = models.PositiveIntegerField("库存数量",default=0)
    image = models.ImageField("商品图片",upload_to=product_image_path,blank=True)
    active = models.BooleanField("上架销售",default=True)
    featured = models.BooleanField("首页精选",default=False)
    created_at = models.DateTimeField("创建时间",auto_now_add=True)
    updated_at = models.DateTimeField("更新时间",auto_now=True)
    class Meta:
        ordering=["-featured","-created_at"]
        verbose_name="商品"
        verbose_name_plural="商品管理"
        constraints=[models.CheckConstraint(condition=models.Q(price__gt=0),name="product_price_positive")]
        indexes=[models.Index(fields=["active","category"]),models.Index(fields=["active","featured"])]
    def __str__(self):return self.name

class Order(models.Model):
    class Status(models.TextChoices):
        PAID="paid","模拟已付款 / 待发货"
        SHIPPED="shipped","已发货"
        COMPLETED="completed","已完成"
    number = models.UUIDField("订单编号",default=uuid.uuid4,unique=True,editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name="orders",verbose_name="顾客")
    recipient = models.CharField("收货人",max_length=80)
    phone = models.CharField("联系电话",max_length=40)
    address = models.CharField("收货地址",max_length=400)
    email = models.EmailField("通知邮箱")
    total = models.DecimalField("订单金额",max_digits=14,decimal_places=2)
    status = models.CharField("订单状态",max_length=16,choices=Status.choices,default=Status.PAID)
    tracking = models.CharField("物流单号",max_length=120,blank=True)
    created_at = models.DateTimeField("下单时间",auto_now_add=True)
    shipped_at = models.DateTimeField("发货时间",blank=True,null=True)
    completed_at = models.DateTimeField("完成时间",blank=True,null=True)
    class Meta:
        ordering=["-created_at"]
        verbose_name="订单"
        verbose_name_plural="订单管理"
        indexes=[models.Index(fields=["user","created_at"]),models.Index(fields=["status","created_at"])]
    def __str__(self):return str(self.number)

class OrderItem(models.Model):
    order = models.ForeignKey(Order,on_delete=models.CASCADE,related_name="items",verbose_name="订单")
    product = models.ForeignKey(Product,null=True,blank=True,on_delete=models.SET_NULL,verbose_name="商品")
    product_name = models.CharField("商品名称快照",max_length=150)
    sku = models.CharField("商品编号快照",max_length=48)
    price = models.DecimalField("成交单价",max_digits=10,decimal_places=2)
    quantity = models.PositiveIntegerField("购买数量")
    class Meta:
        verbose_name="订单明细"
        verbose_name_plural=verbose_name
        constraints=[models.CheckConstraint(condition=models.Q(quantity__gt=0),name="order_quantity_positive")]
    @property
    def subtotal(self):return self.price*self.quantity

class MailLog(models.Model):
    class Status(models.TextChoices):
        PENDING="pending","待发送"
        SENT="sent","已发送"
        DEMO="demo","演示邮件（未实际发送）"
        FAILED="failed","发送失败"
    order = models.ForeignKey(Order,on_delete=models.CASCADE,related_name="mail_logs",verbose_name="订单")
    recipient=models.EmailField("收件人")
    subject=models.CharField("主题",max_length=200)
    body=models.TextField("邮件内容")
    status=models.CharField("状态",max_length=16,choices=Status.choices,default=Status.PENDING)
    error=models.CharField("错误信息",max_length=300,blank=True)
    created_at=models.DateTimeField("创建时间",auto_now_add=True)
    sent_at=models.DateTimeField("发送时间",null=True,blank=True)
    class Meta:
        ordering=["-created_at"]
        verbose_name="发货邮件"
        verbose_name_plural="邮件发送记录"

class Activity(models.Model):
    user=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,on_delete=models.SET_NULL,verbose_name="用户")
    action=models.CharField("操作",max_length=30)
    detail=models.CharField("详情",max_length=250)
    created_at=models.DateTimeField("时间",auto_now_add=True)
    class Meta:
        ordering=["-created_at"]
        verbose_name="操作记录"
        verbose_name_plural="浏览与购买日志"
