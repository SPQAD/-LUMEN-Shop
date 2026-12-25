import io,tempfile,shutil
from decimal import Decimal
from pathlib import Path
from PIL import Image
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase,override_settings
from django.urls import reverse
from django.core import mail
from .models import Category,Product,Order,MailLog,Activity
from .services import place_order,ship_order,retry_notice,complete_order,CheckoutError

@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",MAIL_MODE="console")
class StoreTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        c=Category.objects.create(name="装备")
        cls.p=Product.objects.create(category=c,sku="L-01",name="测试背包",description="产品描述",price=Decimal("99.90"),stock=3)
        cls.user=User.objects.create_user(username="customer",email="buyer@example.com",password="Good-Password!49")
        cls.other=User.objects.create_user(username="another",password="Good-Password!50")
        cls.admin=User.objects.create_superuser(username="owner",password="Good-Admin!51",email="owner@example.com")
    def setUp(self):
        self.tmp=tempfile.mkdtemp()
        self.override=override_settings(MEDIA_ROOT=self.tmp)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.addCleanup(shutil.rmtree,self.tmp,ignore_errors=True)
    def checkout_details(self):
        return {"recipient":"测试","phone":"000000000","address":"虚拟测试地址","email":"buyer@example.com","confirm":True}
    def buy(self,qty=2):
        self.client.force_login(self.user)
        resp=self.client.post(reverse("cart_add",args=[self.p.pk]),{"quantity":qty})
        self.assertRedirects(resp,reverse("cart"))
        self.assertEqual(self.client.get(reverse("checkout")).status_code,200)
        resp=self.client.post(reverse("checkout"),self.checkout_details())
        order=Order.objects.get(user=self.user)
        self.assertRedirects(resp,reverse("order_detail",args=[order.number]))
        return order
    def test_catalogue_search_detail_register_logout(self):
        self.assertContains(self.client.get("/"),"测试背包")
        self.assertNotContains(self.client.get("/?q=不存在"),"测试背包")
        self.assertEqual(self.client.get(reverse("detail",args=[self.p.pk])).status_code,200)
        r=self.client.post(reverse("register"),{"username":"new_customer","first_name":"顾客","email":"new@example.com","password1":"H7!rV9qM2zLk55","password2":"H7!rV9qM2zLk55"})
        self.assertRedirects(r,reverse("home"))
        self.assertTrue(User.objects.filter(username="new_customer").exists())
        self.assertEqual(self.client.get(reverse("orders")).status_code,200)
        self.assertEqual(self.client.post(reverse("logout")).status_code,302)
        self.assertEqual(self.client.get(reverse("orders")).status_code,302)
    def test_order_stock_and_ownership(self):
        order=self.buy()
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock,1)
        self.assertEqual(order.total,Decimal("199.80"))
        self.assertEqual(order.items.first().product_name,"测试背包")
        self.assertTrue(Activity.objects.filter(action="购买",user=self.user).exists())
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("order_detail",args=[order.number])).status_code,404)
        self.assertEqual(self.client.get("/admin/sales/").status_code,302)
    def test_inventory_atomic_and_price(self):
        with self.assertRaises(CheckoutError):
            place_order(self.user,{str(self.p.pk):4},self.checkout_details())
        with self.assertRaises(CheckoutError):
            place_order(self.user,{str(self.p.pk):1},self.checkout_details(),expected_total=Decimal("1.00"))
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock,3)
        self.assertFalse(Order.objects.exists())
    def test_admin_upload_edit_delete(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get("/admin/").status_code,200)
        f=io.BytesIO();Image.new("RGB",(64,64),"green").save(f,format="PNG")
        upload=SimpleUploadedFile("product.png",f.getvalue(),content_type="image/png")
        response=self.client.post(reverse("admin:shop_product_add"),{"name":"新增商品","sku":"NEW01","category":self.p.category_id,"description":"描述","price":"19.99","stock":"20","image":upload,"active":"on","_save":"保存"})
        self.assertEqual(response.status_code,302,response.content[:1000])
        p=Product.objects.get(sku="NEW01")
        self.assertTrue(Path(p.image.path).is_file())
        self.assertContains(self.client.get("/"),"新增商品")
        response=self.client.post(reverse("admin:shop_product_change",args=[p.pk]),{"name":"改名商品","sku":"NEW01","category":p.category_id,"description":"新描述","price":"29.99","stock":"15","active":"on","_save":"保存"})
        self.assertEqual(response.status_code,302)
        p.refresh_from_db();self.assertEqual(p.stock,15);self.assertEqual(p.price,Decimal("29.99"))
        response=self.client.post(reverse("admin:shop_product_delete",args=[p.pk]),{"post":"yes"})
        self.assertEqual(response.status_code,302)
        self.assertFalse(Product.objects.filter(pk=p.pk).exists())
    def test_shipping_mail_retry_and_report(self):
        order=self.buy(1)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("admin:shop_order_change",args=[order.pk])),"确认发货")
        r=self.client.post(reverse("admin:shop_order_ship",args=[order.pk]),{"tracking":"TEST1234"})
        self.assertEqual(r.status_code,302)
        order.refresh_from_db()
        self.assertEqual(order.status,Order.Status.SHIPPED)
        self.assertEqual(order.tracking,"TEST1234")
        self.assertEqual(MailLog.objects.first().status,MailLog.Status.DEMO)
        self.assertEqual(len(mail.outbox),1)
        self.assertIn("TEST1234",mail.outbox[0].body)
        self.assertEqual(self.client.post(reverse("admin:shop_order_retry",args=[order.pk])).status_code,302)
        self.assertEqual(MailLog.objects.count(),2)
        self.assertEqual(self.client.post(reverse("admin:shop_order_complete",args=[order.pk])).status_code,302)
        order.refresh_from_db();self.assertEqual(order.status,Order.Status.COMPLETED)
        self.assertContains(self.client.get(reverse("sales_report")),"99.90")
        r=self.client.get(reverse("sales_csv"))
        self.assertEqual(r.status_code,200);self.assertIn("99.90",r.content.decode("utf-8"))
    @override_settings(MAIL_MODE="smtp")
    def test_smtp_success_logic_with_test_backend(self):
        order=place_order(self.user,{str(self.p.pk):1},self.checkout_details())
        self.assertEqual(ship_order(order.pk,"M123"),MailLog.Status.SENT)
        self.assertEqual(MailLog.objects.first().status,MailLog.Status.SENT)
